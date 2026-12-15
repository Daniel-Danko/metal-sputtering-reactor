#!/bin/bash
# Shows the IXION VM state and the run's latest progress lines.
P=$(gcloud config get-value project 2>/dev/null); BUCKET=${P}-ixion
HERE=$(cd "$(dirname "$0")" && pwd); ZONE=$(cat $HERE/.zone 2>/dev/null || echo europe-west4-a)
echo "VM: $(gcloud compute instances describe ixion-gpu --zone=$ZONE \
  --format='value(status)' 2>/dev/null || echo 'not found')"
echo "--- last progress (time t_us  V  I ...):"
gsutil cat gs://$BUCKET/status.txt 2>/dev/null | tail -${1:-8} || echo "no status yet"
