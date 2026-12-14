#!/bin/bash
# Magnetron V3.1 with electron-argon collisions (MCC), at C2 = -1450 At by default.
# Usage (WSL, from this folder):
#   bash run_v31_mcc.sh                 # check: 200 primaries, 200 ns   (~10-15 min)
#   bash run_v31_mcc.sh 1000 3000       # full:  1000 primaries, 3000 ns (several hours)
#   C2=-1500 PRESSURE=1.0 bash run_v31_mcc.sh 1000 3000
set -eo pipefail
cd "$(dirname "$0")"
exec > >(tee -a run_v31_mcc.log) 2>&1
echo "===== run_v31_mcc.sh $(date)"
N_E=${1:-200}; T_NS=${2:-200}
C2=${C2:--1450}; PRESSURE=${PRESSURE:-0.5}
S="c2m${C2#-}"
GRID="magnetron_v31_${S}_grid.fld"; FIELD="magnetron_v31_B3d_${S}.h5"
SUF="_${S}"; [ "$PRESSURE" != "0.5" ] && SUF="${SUF}_${PRESSURE}Pa"
TAG="mcc_${T_NS}ns_${N_E}e_v31${SUF}"

if [ "$VIRTUAL_ENV" != "$HOME/venvs/warpx-gpu" ]; then
  [ -n "$VIRTUAL_ENV" ] && { deactivate 2>/dev/null || true; }
  source ~/venvs/warpx-gpu/bin/activate
fi
python -c "import pywarpx, openpmd_api" || { echo "ERROR: pywarpx/openpmd_api missing in ~/venvs/warpx-gpu"; exit 1; }
[ -f "$GRID" ] || { echo "ERROR: $GRID missing (run the FEMM model for C2=${C2} first, e.g. via run_v31_c2sweep.sh)"; exit 1; }
[ -d ../warpx-data/MCC_cross_sections/Ar ] || { echo "ERROR: ../warpx-data/MCC_cross_sections/Ar not found"; exit 1; }

cat "magnetron_v31_${S}_summary.txt"
[ -f "$FIELD" ] || python rz_to_3d_openpmd.py "$GRID" "$FIELD" --half-width 0.077 --zmax 0.095

TOTAL=$(python -c "print(int(round(${T_NS}e-9/5e-12)))")
echo "WarpX + MCC: ${N_E} primaries, Ar ${PRESSURE} Pa, ${TOTAL} steps (full output in ${TAG}.log). Progress every 2 min:"
python -u ensemble_mcc_v31.py "$N_E" "$T_NS" --field "$FIELD" --suffix "$SUF" --pressure "$PRESSURE" > "${TAG}.log" 2>&1 &
PID=$!
while kill -0 $PID 2>/dev/null; do
  sleep 120
  ST=$( (tail -c 300000 "${TAG}.log" 2>/dev/null | grep "^STEP .* ends" || true) | tail -1 | awk '{print $2}')
  CN=$( (tail -1 "${TAG}_output/counts.txt" 2>/dev/null || true) | awk '{printf "electrons %d, ions %d", $4, $5}')
  [ -n "$ST" ] && echo "  $(date +%H:%M)  step ${ST} / ${TOTAL} ($(( 100 * ST / TOTAL ))%)   ${CN}"
done
if ! wait $PID; then
  echo "ERROR: WarpX run failed - last lines of ${TAG}.log:"; tail -40 "${TAG}.log"; exit 1
fi
grep "DONE:" "${TAG}.log"
python analysis_mcc_v31.py "$TAG"
echo "MCC RUN DONE"
