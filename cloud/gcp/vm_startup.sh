#!/bin/bash
# Runs as root on EVERY boot of the IXION GPU VM (it is the VM's startup-script).
#   first boot : waits for the NVIDIA driver, builds WarpX (RZ, CUDA, double), fetches inputs
#   every boot : starts the RZ PIC-MCC run, or continues it from the newest checkpoint
#   always     : copies the outputs to the storage bucket every 10 min; stops the VM when done
# Settings come from the VM's metadata: bucket, t-us, branch, warpx-version, rz-args.
exec >> /var/log/ixion.log 2>&1
echo "===== boot $(date -u)"
md() { curl -fs -H "Metadata-Flavor: Google" \
  "http://metadata.google.internal/computeMetadata/v1/instance/attributes/$1"; }
BUCKET=$(md bucket); T_US=$(md t-us); BRANCH=$(md branch); WX=$(md warpx-version)
RZ_ARGS=$(md rz-args || true)
T_US=${T_US:-10}; BRANCH=${BRANCH:-magnetron-v3.1}; WX=${WX:-26.10}
ROOT=/opt/ixion; RUN=$ROOT/run; VENV=$ROOT/venv
mkdir -p $RUN
# ---- 0. disk space: checkpoints are large (100s of MB each). Finished runs keep none, an
#         unfinished run keeps its 2 newest; old apt/journal files go too.
prune_chk() {
  for D in $RUN/rzpic_*_output; do
    [ -d $D/chk ] || continue
    N=$(basename $D | sed -n 's/^rzpic_.*_shield_\(.*\)_output$/\1/p')
    if { [ -n "$N" ] && [ -f $RUN/DONE_$N ]; } || { [ -z "$N" ] && [ -f $RUN/DONE ]; }; then
      rm -rf $D/chk
    else
      ls -d $D/chk/chk* 2>/dev/null | sort -V | head -n -2 | xargs -r rm -rf
    fi
  done
}
prune_chk; apt-get clean >/dev/null 2>&1; journalctl --vacuum-size=100M >/dev/null 2>&1
echo "disk after cleanup: $(df -h / | tail -1)"
status() { echo "$(date -u +%F_%T) $*" | tee -a $RUN/status.txt
           gsutil -q cp $RUN/status.txt gs://$BUCKET/status.txt || true; }

# ---- 1. GPU driver (Deep Learning VM installs it on first boot)
# Volta/Pascal (V100/P100) cannot run NVIDIA's "open" kernel module that newer images ship.
# If that module is loaded on such a GPU, swap in the classic one of the same version, reboot.
OLDGPU=$(lspci | grep -iE "GV100|GP100|V100|P100")
for i in $(seq 1 120); do
  nvidia-smi >/dev/null 2>&1 && break
  NSWAP=$(cat /opt/ixion_driver_swaps 2>/dev/null || echo 0)     # at most 2 swap-and-reboot attempts
  if [ -n "$OLDGPU" ] && [ "$NSWAP" -lt 2 ] && modinfo -F license nvidia 2>/dev/null | grep -q MIT; then
    echo $((NSWAP+1)) > /opt/ixion_driver_swaps
    V=$(modinfo -F version nvidia | cut -d. -f1)
    echo "open NVIDIA module on Volta/Pascal - installing the classic $V module"
    A="apt-get -o DPkg::Lock::Timeout=900 -y"      # wait for Ubuntu's own first-boot updates
    # classic module for the running kernel AND, via the -gcp package, for kernels Ubuntu installs later;
    # the open variant is removed for every kernel
    $A update && $A install linux-modules-nvidia-$V-server-gcp linux-modules-nvidia-$V-server-$(uname -r) \
      && { $A remove "linux-modules-nvidia-$V-server-open-*" || true; } \
      && depmod -a && touch /opt/ixion_driver_fixed && status "classic NVIDIA module installed - rebooting" \
      && reboot && exit 0
    status "driver swap failed (see /var/log/ixion.log) - retrying"
  fi
  sleep 20
done
nvidia-smi >/dev/null 2>&1 || { status "ERROR: no NVIDIA driver after 40 min"; exit 1; }
GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
case "$GPU" in *V100*) ARCH=7.0;; *P100*) ARCH=6.0;; *A100*) ARCH=8.0;; *T4*) ARCH=7.5;;
  *L4*) ARCH=8.9;; *H100*) ARCH=9.0;; *) ARCH=7.0;; esac
status "GPU: $GPU (sm_${ARCH/./})"

# ---- 2. inputs: repo (scripts + RZ field) and argon cross-sections
if [ ! -d $ROOT/repo ]; then
  git clone -q --depth 1 -b $BRANCH https://github.com/Daniel-Danko/metal-sputtering-reactor \
    $ROOT/repo || git clone -q --depth 1 https://github.com/Daniel-Danko/metal-sputtering-reactor $ROOT/repo
  git clone -q --depth 1 https://github.com/BLAST-WarpX/warpx-data $ROOT/warpx-data \
    || git clone -q --depth 1 https://github.com/ECP-WarpX/warpx-data $ROOT/warpx-data
fi
git -C $ROOT/repo pull -q || true      # newest scripts on every boot
cp $ROOT/repo/simulation/plasma/warpx-magnetron-v3.1/scripts/*.py $RUN/
cp -n $ROOT/repo/simulation/femm/magnetron-v3.1/field_export/magnetron_v31_Brz_c2m1450.h5 $RUN/

# ---- 3. WarpX build (once, ~30-60 min)
if [ ! -f $ROOT/warpx_built ]; then
  status "building WarpX $WX for sm_${ARCH/./} (30-60 min)"
  apt-get -o DPkg::Lock::Timeout=900 update -qq && apt-get -o DPkg::Lock::Timeout=900 install -y -qq build-essential cmake ninja-build libhdf5-dev python3-venv python3-dev git
  [ -d $VENV ] || python3 -m venv $VENV; . $VENV/bin/activate
  pip install -q --upgrade pip wheel setuptools "cmake>=3.24" numpy scipy h5py picmistandard periodictable
  [ -d $ROOT/warpx/.git ] || git clone -q --depth 1 -b $WX https://github.com/BLAST-WarpX/warpx \
    $ROOT/warpx || git clone -q --depth 1 https://github.com/BLAST-WarpX/warpx $ROOT/warpx
  [ -f $ROOT/build/build.ninja ] || rm -rf $ROOT/build   # keep a half-done build
  [ -f $ROOT/warpx/requirements.txt ] && pip install -q -r $ROOT/warpx/requirements.txt
  export CXX=$(which g++) CC=$(which gcc)
  export CUDACXX=$(ls -d /usr/local/cuda/bin/nvcc 2>/dev/null || which nvcc)
  cmake -S $ROOT/warpx -B $ROOT/build -G Ninja -DWarpX_COMPUTE=CUDA -DWarpX_DIMS=RZ \
    -DWarpX_PYTHON=ON -DWarpX_EB=ON -DWarpX_OPENPMD=ON -DWarpX_PRECISION=DOUBLE \
    -DWarpX_MPI=OFF -DWarpX_FFT=OFF -DAMReX_CUDA_ARCH=$ARCH -DCMAKE_BUILD_TYPE=Release \
    || { status "ERROR: cmake failed, see /var/log/ixion.log"; exit 1; }
  cmake --build $ROOT/build --target pip_install -j 6 \
    || { status "ERROR: WarpX build failed, see /var/log/ixion.log"; exit 1; }
  touch $ROOT/warpx_built; status "WarpX built"
fi
. $VENV/bin/activate

# ---- 3b. fields for other coil settings: any "--field magnetron_v31_Brz_<S>.h5" in the queue is
#          converted from the repo's FEMM grid magnetron_v31_<S>_grid.fld (once)
FE=$ROOT/repo/simulation/femm/magnetron-v3.1/field_export
for F in $(md runs | grep -v '^[[:space:]]*#' | grep -o -- '--field [^ ]*' | awk '{print $2}' | sort -u); do
  [ -f $RUN/$F ] && continue
  S=$(echo $F | sed -n 's/^magnetron_v31_Brz_\(.*\)\.h5$/\1/p')
  [ -n "$S" ] && [ -f $FE/magnetron_v31_${S}_grid.fld ] || { status "ERROR: no FEMM grid for $F"; continue; }
  python -c "import openpmd_api" 2>/dev/null || pip install -q openpmd-api
  python $RUN/ansys_fld_to_openpmd.py $FE/magnetron_v31_${S}_grid.fld $RUN/$F --geometry rz --length-unit mm \
    && status "field $F converted" || status "ERROR: converting $F failed"
done

# ---- 4. run queue: metadata "runs" (lines "name | args"); a single run (t-us) if empty
cd $RUN
md runs > $RUN/runs.txt 2>/dev/null || true
grep -qv '^[[:space:]]*\(#\|$\)' $RUN/runs.txt 2>/dev/null \
  || echo "base | --t-us $T_US $RZ_ARGS" > $RUN/runs.txt

sync_out() { gsutil -m -q rsync -r -x '.*/chk/.*' $RUN gs://$BUCKET/run >/dev/null 2>&1; }
( while true; do sleep 600; prune_chk; sync_out
    LOG=$(cat $RUN/current_log 2>/dev/null)
    L=$(grep "^CIRCUIT" "$LOG" 2>/dev/null | tail -1)
    [ -n "$L" ] && status "[$(basename $LOG .log | sed 's/rzpic_//')] ${L#CIRCUIT }"
  done ) &
SYNC=$!

while IFS='|' read -r NAME ARGS; do
  NAME=$(echo $NAME | tr -d ' '); case "$NAME" in ""|\#*) continue;; esac
  [ -f $RUN/DONE_$NAME ] && continue
  OUT=$(ls -d rzpic_*_shield_${NAME}_output 2>/dev/null | head -1); EXTRA=""
  if [ -n "$OUT" ]; then CK=$(ls -d $OUT/chk/chk* 2>/dev/null | sort -V | tail -1)
    [ -n "$CK" ] && EXTRA="--restart $CK"; fi
  status "[$NAME] starting: $ARGS ${EXTRA:-from t=0}"
  echo $RUN/rzpic_$NAME.log > $RUN/current_log
  for TRY in 1 2; do
    T0=$(date +%s)
    python -u magnetron_rz_pic.py --xs $ROOT/warpx-data/MCC_cross_sections/Ar --suffix _$NAME \
      $ARGS $EXTRA >> $RUN/rzpic_$NAME.log 2>&1 < /dev/null
    grep -q " DONE:" $RUN/rzpic_$NAME.log && break
    # a restart that dies within 10 min = broken newest checkpoint: drop it, use the one before
    if [ -n "$CK" ] && [ $(( $(date +%s) - T0 )) -lt 600 ]; then
      status "[$NAME] checkpoint $(basename $CK) unusable - trying the previous one"
      rm -rf $CK; CK=$(ls -d $OUT/chk/chk* 2>/dev/null | sort -V | tail -1)
      EXTRA=""; [ -n "$CK" ] && EXTRA="--restart $CK"
    else break; fi
  done
  if grep -q " DONE:" $RUN/rzpic_$NAME.log; then
    touch $RUN/DONE_$NAME; sync_out; status "[$NAME] RUN DONE"
  else
    kill $SYNC; sync_out
    status "ERROR [$NAME]: run stopped - see gs://$BUCKET/run/rzpic_$NAME.log; stopping VM"
    shutdown -h now; exit 1
  fi
done < $RUN/runs.txt
kill $SYNC 2>/dev/null; sync_out
status "ALL RUNS DONE - outputs saved - stopping VM"
shutdown -h now
