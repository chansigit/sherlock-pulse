# sherlock-busy

`cluster-busy` prints a one-shot snapshot of how busy Stanford's [Sherlock](https://www.sherlock.stanford.edu/) cluster is:
CPU core and GPU allocation, GPUs you can actually use, and queue pressure, for the whole cluster and for the partitions you can see.

Single Python file, standard library only (Python 3.6+). Table and chart labels are in Chinese; JSON keys are in English.
This is an unofficial tool, not affiliated with Stanford Research Computing.

## Install

```bash
git clone https://github.com/chansigit/sherlock-busy.git
mkdir -p ~/.local/bin
ln -s "$PWD/sherlock-busy/cluster-busy" ~/.local/bin/cluster-busy   # any directory on your PATH
```

## Usage

```bash
cluster-busy          # tables + terminal bar charts
cluster-busy --json   # JSON only
cluster-busy --test   # self-test, does not query Slurm
```

Example chart (illustrative numbers; `█` allocated, `▒` free but unusable, `░` usable):

```
GPU 卡分配
  全集群 │██████████████████████████████████▒▒░░░░│  85% 已分配，可用 100 / 1000 卡
```

## What the numbers mean

- **Allocation (分配率, `alloc_ratio`)**: resources held by jobs ÷ total. It is not utilization: an allocated GPU may be idle.
- **Usable GPUs (真正可用, `usable`)**: free GPUs on nodes that still have at least one free core and 8 GB of unallocated memory. You may still have to queue for them.
- **Unavailable nodes (不可用, `nodes_unavailable`)**: drained, down, rebooting, reserved, etc. Excluded from totals.
- **Queued (排队, `queued`)**: cores/GPUs requested by pending jobs, with array tasks expanded. Held, dependency-blocked and not-yet-eligible jobs are skipped. Cluster rows count each job once; a job submitted to several partitions counts in each of them, so partition rows do not add up.

## Please be gentle with the scheduler

Each run makes one `scontrol`, one `sinfo` and one `squeue` call. Do not put it in `watch` or a loop; leave at least 60 seconds between runs.

## Other Slurm clusters

It relies on Sherlock conventions: `GPU_SKU:` node features, a partition named `gpu`, and `gres/gpu` in TRES. Adjust these elsewhere.
