#!/bin/bash
# Starts the stopped IXION VM again (after a spot interruption or the 72 h limit).
# The run continues from its newest checkpoint by itself.
HERE=$(cd "$(dirname "$0")" && pwd); ZONE=$(cat $HERE/.zone 2>/dev/null || echo europe-west4-a)
gcloud compute instances start ixion-gpu --zone=$ZONE && echo "Started. Check with: bash status.sh"
