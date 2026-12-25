# IXION on Google Cloud (one spot GPU)

Runs the self-consistent RZ PIC-MCC magnetron simulation on a spot V100 (P100 fallback).
Everything is fetched from GitHub; nothing needs uploading.

In Cloud Shell:

```
git clone -b magnetron-v3.1 --depth 1 https://github.com/Daniel-Danko/metal-sputtering-reactor
cd metal-sputtering-reactor/cloud/gcp
bash create_vm.sh 10
```

| Script | Does |
|---|---|
| `queue_runs.sh` | Load the run list `runs.txt` into the VM and start it (creates the VM if it was deleted). The VM runs the list top to bottom and stops when done |
| `create_vm.sh [us]` | Bucket + spot GPU VM; the VM builds WarpX (~1 h) and runs by itself |
| `status.sh` | VM state and the latest progress lines (time, voltage, current) |
| `resume.sh` | Start the VM again after a spot interruption or the 20 h limit; continues from the newest checkpoint |
| `download_lean.sh` | Zip only the files needed for figures (logs, erosion, a few field dumps per run): ~100-300 MB |
| `download.sh` | Zip the outputs (without checkpoints) for download from Cloud Shell |
| `delete.sh` | Delete the VM and its disk (the results bucket is kept) |

Safety: the VM stops itself when the run is done and after at most 20 h per start.
`vm_startup.sh` is the VM's boot script (build, run/continue, sync to `gs://<project>-ixion`).
