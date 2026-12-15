#!/bin/bash
# Loads the run list (runs.txt) and the newest startup script into the IXION VM and starts it.
# If the VM was deleted, creates it again (WarpX is then rebuilt first, ~1 h).
# Edit runs.txt to change the queue, then:  bash queue_runs.sh
P=$(gcloud config get-value project 2>/dev/null)
HERE=$(cd "$(dirname "$0")" && pwd); ZONE=$(cat $HERE/.zone 2>/dev/null || echo europe-west4-a)
if ! gcloud compute instances describe ixion-gpu --zone=$ZONE >/dev/null 2>&1; then
  echo "VM not found - creating it"; RUNS_FILE=$HERE/runs.txt bash $HERE/create_vm.sh; exit
fi
gcloud compute instances add-metadata ixion-gpu --zone=$ZONE \
  --metadata-from-file=startup-script=$HERE/vm_startup.sh,runs=$HERE/runs.txt \
  && echo "run queue loaded:" && grep -v '^#' $HERE/runs.txt
ST=$(gcloud compute instances describe ixion-gpu --zone=$ZONE --format='value(status)')
if [ "$ST" = "RUNNING" ]; then gcloud compute instances reset ixion-gpu --zone=$ZONE
else
  # the queue takes ~3 days: allow 72 h per start (it still stops itself when the queue is done)
  gcloud compute instances set-scheduling ixion-gpu --zone=$ZONE --max-run-duration=72h \
    --instance-termination-action=STOP >/dev/null 2>&1 && echo "time limit per start: 72 h"
  gcloud compute instances start ixion-gpu --zone=$ZONE; fi
echo "VM started - check progress with: bash status.sh"
