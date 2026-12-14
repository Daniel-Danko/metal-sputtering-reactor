#!/bin/bash
# Magnetron V3.1 - C2 (secondary coil) sweep.
# For every C2 value: FEMM (Fusion section) -> 3D openPMD field -> WarpX confinement ensemble -> analysis.
# C1 stays at +3000 At. The C2 = -1800 At case is the finished baseline (ensemble_*_v31) and is reused.
#
# Usage (WSL, from this folder):
#   bash run_v31_c2sweep.sh                       # C2 = -1200 -1500 -2100 -2400 At, 500 gyro, 500 e  (~50 min each)
#   C2_LIST="-1500 -2100" bash run_v31_c2sweep.sh  # choose values
#   bash run_v31_c2sweep.sh 50 200                # quick check (50 gyro, 200 e, ~6 min each)
#   KEEP_FIELDS=0 bash run_v31_c2sweep.sh         # delete each 0.63 GB 3D field after its run
# Afterwards: python v31_c2_sweep_summary.py  (also run automatically at the end)
set -eo pipefail
cd "$(dirname "$0")"
exec > >(tee -a run_v31_c2sweep.log) 2>&1
echo "===== run_v31_c2sweep.sh $(date)"
N_GYRO=${1:-500}; N_E=${2:-500}
C2_LIST=${C2_LIST:-"-1200 -1500 -2100 -2400"}
KEEP_FIELDS=${KEEP_FIELDS:-1}

if [ "$VIRTUAL_ENV" != "$HOME/venvs/warpx-gpu" ]; then
  [ -n "$VIRTUAL_ENV" ] && { deactivate 2>/dev/null || true; }
  source ~/venvs/warpx-gpu/bin/activate
fi
python -c "import pywarpx, openpmd_api" || { echo "ERROR: pywarpx/openpmd_api missing in ~/venvs/warpx-gpu"; exit 1; }

# locate FEMM (same search as run_v31.sh)
if [ -z "$FEMM" ]; then
  for p in /mnt/d/femm42/bin/femm.exe /mnt/c/femm42/bin/femm.exe "/mnt/c/Program Files/femm42/bin/femm.exe"; do
    [ -f "$p" ] && FEMM="$p" && break
  done
fi
[ -z "$FEMM" ] && FEMM=$( (find /mnt/d -maxdepth 5 -iname femm.exe 2>/dev/null || true) | head -1)
[ -z "$FEMM" ] && { echo "ERROR: femm.exe not found. Run: FEMM=\"/mnt/d/.../femm.exe\" bash run_v31_c2sweep.sh"; exit 1; }
echo "FEMM: $FEMM   C2 values: $C2_LIST   ensemble: ${N_GYRO} gyro x ${N_E} e"

BASE_LUA=magnetron_v31_fusion_ext.lua
for C2 in $C2_LIST; do
  S="c2m${C2#-}"; [ "${C2:0:1}" != "-" ] && S="c2p${C2}"
  NAME="magnetron_v31_${S}"
  LUA="${NAME}.lua"; GRID="${NAME}_grid.fld"; DONE="${NAME}_done.txt"; FIELD="magnetron_v31_B3d_${S}.h5"
  TAG="ensemble_${N_GYRO}g_${N_E}e_v31_${S}"
  echo; echo "########## C2 = ${C2} At  (${S}) ##########"

  if [ -f "${TAG}_analysis/losses.csv" ]; then echo "already done: ${TAG}"; continue; fi

  # 1) FEMM model with this C2 value
  if [ ! -f "$DONE" ]; then
    sed -e "s/^NI1, NI2 = 3000, -1800/NI1, NI2 = 3000, ${C2}/" \
        -e "s/^OUTNAME  = \"magnetron_v31_fusion_ext\"/OUTNAME  = \"${NAME}\"/" "$BASE_LUA" > "$LUA"
    grep -q "NI1, NI2 = 3000, ${C2}" "$LUA" || { echo "ERROR: could not set C2 in $LUA"; exit 1; }
    "$FEMM" "-lua-script=$(wslpath -w "$PWD/$LUA")" -windowhide &
    for i in $(seq 1 360); do [ -f "$DONE" ] && break; sleep 5; done
    [ -f "$DONE" ] || { echo "ERROR: FEMM did not finish for C2=${C2}"; exit 1; }
    taskkill.exe /IM femm.exe /F >/dev/null 2>&1 || true
  fi
  cat "${NAME}_summary.txt"

  # 2) 3D field
  [ -f "$FIELD" ] || python rz_to_3d_openpmd.py "$GRID" "$FIELD" --half-width 0.077 --zmax 0.095

  # 3) ensemble + analysis
  TOTAL=$(( N_GYRO * 480 ))
  echo "WarpX running: ${TOTAL} steps, ${N_E} electrons (full output in ${TAG}.log). Progress every 2 min:"
  python -u ensemble_confinement_v31.py "$N_GYRO" "$N_E" --field "$FIELD" --suffix "_${S}" > "${TAG}.log" 2>&1 &
  PID=$!
  while kill -0 $PID 2>/dev/null; do
    sleep 120
    ST=$( (tail -c 300000 "${TAG}.log" 2>/dev/null | grep "^STEP .* ends" || true) | tail -1 | awk '{print $2}')
    AL=$( (tail -1 "${TAG}_output/survivors.txt" 2>/dev/null || true) | awk '{printf "%d", $4}')
    [ -n "$ST" ] && echo "  $(date +%H:%M)  C2 ${C2}: step ${ST} / ${TOTAL} ($(( 100 * ST / TOTAL ))%)   electrons in volume: ${AL:-?} / ${N_E}"
  done
  if ! wait $PID; then
    echo "ERROR: WarpX run for C2=${C2} failed - last lines of ${TAG}.log:"; tail -30 "${TAG}.log"; exit 1
  fi
  grep "DONE:" "${TAG}.log"
  python ensemble_analysis_v31.py "$TAG"
  [ "$KEEP_FIELDS" = "0" ] && rm -f "$FIELD"
done

python v31_c2_sweep_summary.py "$N_GYRO" "$N_E"
echo "C2 SWEEP DONE"
