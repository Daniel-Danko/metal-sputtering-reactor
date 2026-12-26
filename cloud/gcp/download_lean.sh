#!/bin/bash
# Zips the small result files of every run for analysis (no particle snapshots, no checkpoints):
# circuit logs, particle counts, erosion data, manifests, run logs, and the last 3 field dumps
# of each run (plus every 5th one, for time sequences). Result: ~/ixion_lean.zip
P=$(gcloud config get-value project 2>/dev/null); B=gs://${P}-ixion/run
D=~/ixion_lean; rm -rf $D ~/ixion_lean.zip; mkdir -p $D
gsutil -m -q cp "$B/*.log" "$B/*.json" "$B/*.txt" $D/ 2>/dev/null
for O in $(gsutil ls -d "$B/rzpic_*_output/" 2>/dev/null); do
  N=$(basename $O); mkdir -p $D/$N/fields
  gsutil -m -q cp "$O*.csv" "$O*.txt" "$O*.npz" "$O*.json" $D/$N/ 2>/dev/null
  F=$(gsutil ls "${O}fields/openpmd_*.h5" 2>/dev/null | sort -V)
  SEL=$( (echo "$F" | tail -3; echo "$F" | awk 'NR%5==1') | sort -u -V)
  [ -n "$SEL" ] && echo "$SEL" | gsutil -m -q cp -I $D/$N/fields/
  echo "$N: $(ls $D/$N/fields | wc -l) field dumps"
done
cd ~ && zip -qr ixion_lean.zip ixion_lean && ls -lh ~/ixion_lean.zip
echo "Download it with the Cloud Shell menu (three dots) > Download > ixion_lean.zip"
