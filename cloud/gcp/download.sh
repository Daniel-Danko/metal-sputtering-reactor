#!/bin/bash
# Packs the run outputs from the bucket into one zip you can download from Cloud Shell
# (then: Cloud Shell menu > Download > ixion_run.zip). Checkpoints are left out.
P=$(gcloud config get-value project 2>/dev/null); BUCKET=${P}-ixion
rm -rf ~/ixion_run && mkdir -p ~/ixion_run
gsutil -m -q rsync -r -x '(^|.*/)chk/.*' gs://$BUCKET/run ~/ixion_run
cd ~ && rm -f ixion_run.zip && zip -qr ixion_run.zip ixion_run && ls -lh ~/ixion_run.zip
echo "Download it with the Cloud Shell menu (three dots) > Download > ixion_run.zip"
