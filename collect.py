#!/usr/bin/python3
"""Append one row of cluster totals to data/busy.csv. Run it from scrontab (see scrontab.example)."""
import csv, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "busy.csv")
FIELDS = ["time"] + [p + "_" + k for p, ks in [
    ("gpu", ["total", "free", "usable", "queued"]), ("cpu", ["total", "free", "queued"]),
    ("gpupart", ["total", "free", "usable", "queued"]), ("normal", ["total", "free", "queued"])] for k in ks]


def row(snap, now):
    part = lambda kind, name: next(r for r in snap[kind]["partitions"] if r["name"] == name)
    src = {"gpu": snap["gpus"]["cluster"], "cpu": snap["cpu_cores"]["cluster"][0],
           "gpupart": part("gpus", "gpu"), "normal": part("cpu_cores", "normal")}
    return [now] + [src[f.split("_")[0]][f.split("_")[1]] for f in FIELDS[1:]]


def append(path, values):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    if not new:
        with open(path) as f:
            if f.readline().strip().split(",") != FIELDS:
                sys.exit("unexpected header in %s, not appending" % path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(FIELDS)
        w.writerow(values)


if __name__ == "__main__":
    out = subprocess.run([sys.executable, os.path.join(HERE, "cluster-busy"), "--json"],
                         stdout=subprocess.PIPE, universal_newlines=True, check=True, timeout=200).stdout
    append(OUT, row(json.loads(out), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
