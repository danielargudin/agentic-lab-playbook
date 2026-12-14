#!/usr/bin/env python3
"""gpu_hum: flag idle GPUs.

A GPU is IDLE in a sample when utilization is below a threshold. It is FLAGGED
only after N consecutive idle samples (one quiet second between kernels is not
idleness). A GPU whose reading is missing is UNKNOWN, never idle and never busy.

Input is the CSV that this command prints:
    nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used --format=csv,noheader,nounits
Fixture mode (--fixture FILE) reads one or more snapshots separated by a blank
line, so the logic is testable on a machine without a GPU. Standard library only.
"""
import pathlib
import subprocess
import sys

QUERY = ["nvidia-smi", "--query-gpu=index,name,utilization.gpu,memory.used",
         "--format=csv,noheader,nounits"]


def parse_snapshot(text):
    """Return {index: {"name", "util" (int|None), "mem_mb" (int|None)}}."""
    out = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            continue

        def num(s):
            try:
                return int(float(s))
            except ValueError:
                return None  # "[N/A]" and friends
        idx = parts[0]
        out[idx] = {"name": parts[1], "util": num(parts[2]),
                    "mem_mb": num(parts[3]) if len(parts) > 3 else None}
    return out


def parse_fixture(text):
    snaps, cur = [], []
    for line in text.splitlines() + [""]:
        if line.strip():
            cur.append(line)
        elif cur:
            snaps.append(parse_snapshot("\n".join(cur)))
            cur = []
    return snaps


class IdleTracker:
    def __init__(self, threshold=5, consecutive=3):
        self.threshold, self.consecutive = threshold, consecutive
        self.streak = {}

    def feed(self, snapshot):
        """Feed one snapshot. Returns a list of (index, name, streak) newly or still flagged."""
        flagged = []
        for idx, g in snapshot.items():
            if g["util"] is None:
                self.streak[idx] = 0  # unknown breaks the streak: we do not guess
                continue
            if g["util"] < self.threshold:
                self.streak[idx] = self.streak.get(idx, 0) + 1
            else:
                self.streak[idx] = 0
            if self.streak[idx] >= self.consecutive:
                flagged.append((idx, g["name"], self.streak[idx]))
        return flagged

    def unknown(self, snapshot):
        return [i for i, g in snapshot.items() if g["util"] is None]


def poll_once():
    return parse_snapshot(subprocess.run(QUERY, capture_output=True, text=True, check=True).stdout)


def main(argv=None):
    import argparse
    import time
    p = argparse.ArgumentParser(description="flag idle GPUs")
    p.add_argument("--fixture", help="file of snapshots separated by blank lines (dry run)")
    p.add_argument("--threshold", type=int, default=5, help="idle below this utilization percent")
    p.add_argument("--consecutive", type=int, default=3)
    p.add_argument("--interval", type=float, default=10)
    p.add_argument("--samples", type=int, default=6)
    a = p.parse_args(argv)
    tr = IdleTracker(a.threshold, a.consecutive)
    if a.fixture:
        snaps = parse_fixture(pathlib.Path(a.fixture).read_text(encoding="utf-8"))
    else:
        snaps = None
    last = []
    n = len(snaps) if snaps is not None else a.samples
    for i in range(n):
        try:
            snap = snaps[i] if snaps is not None else poll_once()
        except (OSError, subprocess.CalledProcessError) as e:
            print("UNKNOWN: cannot read GPUs (%s)" % e)
            return 2
        last = tr.feed(snap)
        for u in tr.unknown(snap):
            print("sample %d: GPU %s UNKNOWN" % (i + 1, u))
        if snaps is None and i < n - 1:
            time.sleep(a.interval)
    for idx, name, s in last:
        print("IDLE: GPU %s (%s) under %d%% for %d samples" % (idx, name, a.threshold, s))
    if not last:
        print("no GPU flagged idle")
    return 1 if last else 0


if __name__ == "__main__":
    sys.exit(main())
