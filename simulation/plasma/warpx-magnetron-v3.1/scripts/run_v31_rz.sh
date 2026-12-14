#!/bin/bash
# Magnetron V3.1 - self-consistent RZ PIC-MCC (needs the WarpX build with RZ).
#   bash run_v31_rz.sh test          # makes the RZ field file + 2000-step timing test (~5-15 min)
#   bash run_v31_rz.sh full 15       # full run, 15 us (prints progress every 2 min)
#   bash run_v31_rz.sh restart 15 <checkpoint dir>   # continue an interrupted run
# Extra options go through RZ_ARGS, e.g. RZ_ARGS="--vsupply 650 --rballast 6000" bash run_v31_rz.sh full 15
set -eo pipefail
cd "$(dirname "$0")"
exec > >(tee -a run_v31_rz.log) 2>&1
echo "===== run_v31_rz.sh $* $(date)"
mkdir -p tmp/mpl; export TMPDIR="$PWD/tmp" MPLCONFIGDIR="$PWD/tmp/mpl"
if [ "$VIRTUAL_ENV" != "$HOME/venvs/warpx-gpu" ]; then
  [ -n "$VIRTUAL_ENV" ] && { deactivate 2>/dev/null || true; }
  source ~/venvs/warpx-gpu/bin/activate
fi
python -c "import pywarpx,os,sys; d=os.path.dirname(pywarpx.__file__); sys.exit(0 if any('rz' in f for f in os.listdir(d)) else 1)" \
  || { echo "ERROR: this pywarpx has no RZ library (rebuild with -DWarpX_DIMS='3;RZ')"; exit 1; }
FIELD=magnetron_v31_Brz_c2m1450.h5
[ -f "$FIELD" ] || python ansys_fld_to_openpmd.py magnetron_v31_c2m1450_grid.fld "$FIELD" --geometry rz --length-unit mm
MODE=${1:-test}; T=${2:-15}; RZ_ARGS=${RZ_ARGS:-""}

if [ "$MODE" = "test" ]; then
  python -u magnetron_rz_pic.py --test-steps 1000 $RZ_ARGS > rz_timing.log 2>&1 || { echo "ERROR - last lines:"; tail -40 rz_timing.log; exit 1; }
  grep -E "RZ .* cells|CIRCUIT|DONE|TIMING" rz_timing.log
  exit 0
fi

EXTRA=""; [ "$MODE" = "restart" ] && EXTRA="--restart $3"
LOG=rzpic_${T}us.log
python -u magnetron_rz_pic.py --t-us $T $EXTRA $RZ_ARGS >> $LOG 2>&1 &
P=$!
while kill -0 $P 2>/dev/null; do
  sleep 120
  L=$(grep "^CIRCUIT" $LOG | tail -1)
  [ -n "$L" ] && echo "  $(date +%H:%M)  ${L#CIRCUIT }   (of ${T} us)"
done
wait $P || { echo "ERROR - last lines:"; tail -40 $LOG; exit 1; }
grep "DONE" $LOG
echo "RZ RUN DONE"
