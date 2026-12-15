#!/bin/bash
# Creates the IXION GPU VM (spot V100, P100 as fallback) in Google Cloud.
# Run in Cloud Shell from this folder:   bash create_vm.sh [simulated_us]   (default 10)
# The VM builds WarpX, runs the RZ PIC-MCC magnetron simulation, saves outputs to a
# bucket every 10 min and stops itself when done. Hard limit: 20 h per start.
set -u
T_US=${1:-10}
P=$(gcloud config get-value project 2>/dev/null)
BUCKET=${P}-ixion
VM=ixion-gpu
HERE=$(cd "$(dirname "$0")" && pwd)

echo "Project: $P   bucket: gs://$BUCKET   run: ${T_US} us"
gcloud services enable compute.googleapis.com storage.googleapis.com --project=$P
gsutil ls -b gs://$BUCKET >/dev/null 2>&1 || gsutil mb -l europe-west4 gs://$BUCKET
# let the VM's default service account write to the bucket
PN=$(gcloud projects describe $P --format="value(projectNumber)")
gcloud storage buckets add-iam-policy-binding gs://$BUCKET \
  --member=serviceAccount:$PN-compute@developer.gserviceaccount.com \
  --role=roles/storage.objectAdmin >/dev/null && echo "bucket access granted to the VM"

# newest Deep Learning VM image with CUDA 12 (CUDA 13 no longer supports V100/P100)
IMG=$(gcloud compute images list --project=deeplearning-platform-release \
  --no-standard-images --filter="family~common-cu12 AND family~ubuntu" \
  --sort-by=~creationTimestamp --limit=1 --format="value(name)")
[ -z "$IMG" ] && IMG=$(gcloud compute images list --project=deeplearning-platform-release \
  --no-standard-images --filter="family~common-cu12" \
  --sort-by=~creationTimestamp --limit=1 --format="value(name)")
echo "Image: $IMG"

META="bucket=$BUCKET,t-us=$T_US,branch=magnetron-v3.1,warpx-version=26.10"
META="$META,install-nvidia-driver=True"
for TRY in "nvidia-tesla-v100 europe-west4-a" "nvidia-tesla-v100 europe-west4-b" \
           "nvidia-tesla-v100 europe-west4-c" "nvidia-tesla-p100 europe-west4-a"; do
  set -- $TRY; GPU=$1; ZONE=$2
  echo "--- trying $GPU in $ZONE"
  if gcloud compute instances create $VM --project=$P --zone=$ZONE \
      --machine-type=n1-standard-8 --accelerator=type=$GPU,count=1 \
      --provisioning-model=SPOT --instance-termination-action=STOP \
      --max-run-duration=20h --maintenance-policy=TERMINATE \
      --image=$IMG --image-project=deeplearning-platform-release \
      --boot-disk-size=100GB --boot-disk-type=pd-balanced \
      --scopes=cloud-platform --metadata=$META \
      --metadata-from-file=startup-script=$HERE/vm_startup.sh,runs=${RUNS_FILE:-$HERE/runs.txt}; then
    echo "$ZONE" > $HERE/.zone
    echo
    echo "VM created: $GPU in $ZONE."
    echo "It now installs the driver and builds WarpX (~1 h), then runs by itself."
    echo "Check progress any time with:   bash status.sh"
    exit 0
  fi
done
echo "No GPU capacity right now in europe-west4. Try again later: bash create_vm.sh"
exit 1
