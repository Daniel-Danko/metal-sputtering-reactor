#!/bin/bash
# Magnetron V3.1: FEMM field (Fusion section) -> 3D openPMD -> WarpX confinement ensemble.
# Usage (in WSL, from this folder):  bash run_v31.sh            # short check: 50 gyro, 200 electrons
#                                    bash run_v31.sh 500 500    # decisive run (~1 h)
# If femm.exe is not found automatically:  FEMM="/mnt/c/path/to/femm.exe" bash run_v31.sh
set -eo pipefail
cd "$(dirname "$0")"
exec > >(tee -a run_v31.log) 2>&1
echo "===== run_v31.sh $(date)"
N_GYRO=${1:-50}; N_E=${2:-200}
# always use the WarpX environment (deactivate any other venv first)
if [ "$VIRTUAL_ENV" != "$HOME/venvs/warpx-gpu" ]; then
  [ -n "$VIRTUAL_ENV" ] && { deactivate 2>/dev/null || true; }
  source ~/venvs/warpx-gpu/bin/activate
fi
python -c "import pywarpx, openpmd_api" || { echo "ERROR: pywarpx/openpmd_api missing in ~/venvs/warpx-gpu"; exit 1; }

LUA=magnetron_v31_fusion_ext.lua
GRID=magnetron_v31_fusion_ext_grid.fld
DONE=magnetron_v31_fusion_ext_done.txt
FIELD=magnetron_v31_B3d.h5

# 1) FEMM (only if the extended grid does not exist yet)
if [ ! -f "$DONE" ]; then
  if [ -z "$FEMM" ]; then
    for p in /mnt/d/femm42/bin/femm.exe /mnt/d/femm42/femm.exe "/mnt/d/Program Files/femm42/bin/femm.exe" \
             /mnt/c/femm42/bin/femm.exe "/mnt/c/Program Files/femm42/bin/femm.exe" \
             "/mnt/c/Program Files (x86)/femm42/bin/femm.exe" /mnt/c/temp/femm42/bin/femm.exe; do
      [ -f "$p" ] && FEMM="$p" && break
    done
  fi
  if [ -z "$FEMM" ]; then
    echo "searching for femm.exe on D:\\ and C:\\ (can take a minute)..."
    FEMM=$( (find /mnt/d -maxdepth 5 -iname femm.exe 2>/dev/null || true) | head -1)
    [ -z "$FEMM" ] && FEMM=$( (find /mnt/c/Users/danie -maxdepth 6 -iname femm.exe 2>/dev/null || true) | head -1)
    [ -z "$FEMM" ] && FEMM=$( (find /mnt/c -maxdepth 4 -iname femm.exe 2>/dev/null || true) | head -1)
  fi
  [ -z "$FEMM" ] && { echo "ERROR: femm.exe not found. Run: FEMM=\"/mnt/c/.../femm.exe\" bash run_v31.sh"; exit 1; }
  echo "FEMM: $FEMM"
  "$FEMM" "-lua-script=$(wslpath -w "$PWD/$LUA")" -windowhide &
  echo "FEMM solving + writing the grid (usually 5-15 min)..."
  for i in $(seq 1 360); do
    [ -f "$DONE" ] && break
    sleep 5
    (( i % 12 == 0 )) && echo "  ...$((i*5/60)) min"
  done
  [ -f "$DONE" ] || { echo "ERROR: FEMM did not finish in 30 min"; exit 1; }
  taskkill.exe /IM femm.exe /F >/dev/null 2>&1 || true
  cat magnetron_v31_fusion_ext_summary.txt
fi

# 2) 3D field file
python rz_to_3d_openpmd.py "$GRID" "$FIELD" --half-width 0.077 --zmax 0.095

# 3) confinement ensemble + analysis
python -u ensemble_confinement_v31.py "$N_GYRO" "$N_E" --field "$FIELD"
python ensemble_analysis_v31.py "ensemble_${N_GYRO}g_${N_E}e_v31"
echo "V3.1 RUN DONE"
