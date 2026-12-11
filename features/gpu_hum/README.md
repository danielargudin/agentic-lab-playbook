# gpu_hum

**Problem.** Local GPUs that sit idle while work is queued are wasted money and time; a one-off dip in utilization is not idleness.

**What it does.** Parses `nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used --format=csv,noheader,nounits`, and flags a GPU only after N consecutive samples under a utilization threshold. A reading that is missing (`[N/A]`) is UNKNOWN: it neither flags nor counts as busy, and it resets the streak. `--fixture FILE` replays recorded snapshots (blank-line separated) so the logic runs with no GPU, as in the tests.

**How we use it.** As the "hum" check: if the cards are not humming, queue the next job.

**Adopt.**
```
python gpu_hum.py --threshold 5 --consecutive 3 --interval 10 --samples 6
python gpu_hum.py --fixture fixture_idle.csv      # dry run, exit 1 = idle GPU flagged
```
Exit codes: 0 none idle, 1 idle flagged, 2 cannot read GPUs. Needs `nvidia-smi` on PATH for live mode only.

Test: `python test_gpu_hum.py`
