#!/bin/bash
# Deletes the IXION VM and its disk (stops all compute charges). The bucket with the
# results is kept; delete it separately in the console once you have downloaded them.
HERE=$(cd "$(dirname "$0")" && pwd); ZONE=$(cat $HERE/.zone 2>/dev/null || echo europe-west4-a)
gcloud compute instances delete ixion-gpu --zone=$ZONE
