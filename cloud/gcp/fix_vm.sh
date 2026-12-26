#!/bin/bash
# Repairs an existing IXION VM after a script update: grants the VM write access to the
# bucket, loads the newest startup script into the VM and restarts it (the run then
# continues by itself). Run in Cloud Shell after:  git pull
P=$(gcloud config get-value project 2>/dev/null); BUCKET=${P}-ixion
HERE=$(cd "$(dirname "$0")" && pwd); ZONE=$(cat $HERE/.zone 2>/dev/null || echo europe-west4-a)
PN=$(gcloud projects describe $P --format="value(projectNumber)")
gcloud storage buckets add-iam-policy-binding gs://$BUCKET \
  --member=serviceAccount:$PN-compute@developer.gserviceaccount.com \
  --role=roles/storage.objectAdmin >/dev/null && echo "bucket access granted to the VM"
gcloud compute instances add-metadata ixion-gpu --zone=$ZONE \
  --metadata-from-file=startup-script=$HERE/vm_startup.sh && echo "startup script updated"
gcloud compute instances reset ixion-gpu --zone=$ZONE && echo "VM restarted - check: bash status.sh"
