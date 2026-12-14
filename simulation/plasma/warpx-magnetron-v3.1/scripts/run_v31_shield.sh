#!/bin/bash
# Magnetron V3.1 - Stage A: grounded shield (REACTOR_ATACHMENT_ASSEMBLY_v3) as an absorbing boundary.
# Same tests as before at the operating point (C1 +3000 At, C2 -1450 At), now with the shield ring + PEEK lip:
#   0) 2-minute check that the embedded boundary works
#   1) collisionless trapping test, 2000 electrons, 1200 ns   (~1 h)   -> compare with ensemble_500g_2000e_v31_c2m1450
#   2) MCC run (Ar 0.5 Pa), 200 primaries, 400 ns              (~1.7 h) -> compare with mcc_800ns_200e_v31_c2m1450 at 400 ns
#   3) comparison table + figure (v31_shield_summary.*)
# Usage (WSL, this folder):  bash run_v31_shield.sh
# Shield geometry can be changed: SHIELD_ARGS="--shield-r 0.052 --shield-z0 0.0025" bash run_v31_shield.sh  (then use SUFFIX=_xyz)
set -eo pipefail
cd "$(dirname "$0")"
exec > >(tee -a run_v31_shield.log) 2>&1
echo "===== run_v31_shield.sh $(date)"
mkdir -p tmp/mpl; export TMPDIR="$PWD/tmp" MPLCONFIGDIR="$PWD/tmp/mpl"      # works with a read-only WSL home
if [ "$VIRTUAL_ENV" != "$HOME/venvs/warpx-gpu" ]; then
  [ -n "$VIRTUAL_ENV" ] && { deactivate 2>/dev/null || true; }
  source ~/venvs/warpx-gpu/bin/activate
fi
FIELD=magnetron_v31_B3d_c2m1450.h5
[ -f "$FIELD" ] || { echo "ERROR: $FIELD missing (made by run_v31_mcc.sh)"; exit 1; }
SHIELD_ARGS=${SHIELD_ARGS:-""}
SUFFIX=${SUFFIX:-_c2m1450_shield}

progress () {   # $1 pid  $2 log  $3 total steps  $4 label  $5 count-file kind
  while kill -0 $1 2>/dev/null; do
    sleep 120
    ST=$( (tail -c 300000 "$2" 2>/dev/null | grep "^STEP .* ends" || true) | tail -1 | awk '{print $2}')
    [ -n "$ST" ] && echo "  $(date +%H:%M)  $4: step ${ST} / $3 ($(( 100 * ST / $3 ))%)  $(eval "$5")"
  done
}

# 0) quick check
echo; echo "########## 0) check: 20 gyro, 100 electrons, shield ##########"
python -u ensemble_confinement_v31.py 20 100 --field $FIELD --shield $SHIELD_ARGS --suffix ${SUFFIX}_check > shield_check.log 2>&1 \
  || { echo "ERROR: shield check failed - last lines:"; tail -30 shield_check.log; exit 1; }
grep "DONE:" shield_check.log
ls ensemble_20g_100e_v31${SUFFIX}_check_output/losses/ 2>/dev/null || true

# 1) trapping test
TAG=ensemble_500g_2000e_v31${SUFFIX}
if [ ! -f "${TAG}_analysis/losses.csv" ]; then
  echo; echo "########## 1) trapping test with shield: 240000 steps, 2000 electrons ##########"
  python -u ensemble_confinement_v31.py 500 2000 --field $FIELD --shield $SHIELD_ARGS --suffix $SUFFIX > ${TAG}.log 2>&1 &
  P=$!; progress $P ${TAG}.log 240000 "trapping" "echo electrons in volume: \$( (tail -1 ${TAG}_output/survivors.txt 2>/dev/null || true) | awk '{printf \"%d\", \$4}') / 2000"
  wait $P || { echo "ERROR: trapping run failed:"; tail -30 ${TAG}.log; exit 1; }
  grep "DONE:" ${TAG}.log
  python ensemble_analysis_v31.py $TAG
fi

# 2) MCC run
MTAG=mcc_400ns_200e_v31${SUFFIX}
if ! grep -q "MCC ANALYSIS DONE" ${MTAG}.log 2>/dev/null; then
  echo; echo "########## 2) MCC run with shield: 80000 steps, 200 primaries, Ar 0.5 Pa ##########"
  python -u ensemble_mcc_v31.py 200 400 --field $FIELD --shield $SHIELD_ARGS --suffix $SUFFIX > ${MTAG}.log 2>&1 &
  P=$!; progress $P ${MTAG}.log 80000 "MCC" "awk 'END{printf \"electrons %d, ions %d\", \$4, \$5}' ${MTAG}_output/counts.txt 2>/dev/null"
  wait $P || { echo "ERROR: MCC run failed:"; tail -30 ${MTAG}.log; exit 1; }
  grep "DONE:" ${MTAG}.log
  python analysis_mcc_v31.py $MTAG && echo "MCC ANALYSIS DONE" >> ${MTAG}.log
fi

# 3) comparison
python v31_shield_summary.py --suffix $SUFFIX
echo "SHIELD RUN DONE"
