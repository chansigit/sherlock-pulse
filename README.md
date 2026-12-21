# Sherlock Pulse

![Sherlock GPU and CPU allocation and queue, last 7 days](https://raw.githubusercontent.com/chansigit/sherlock-pulse/data/recent.svg)

Raw data: [view the table](https://github.com/chansigit/sherlock-pulse/blob/data/busy.csv) or [download the CSV](https://raw.githubusercontent.com/chansigit/sherlock-pulse/data/busy.csv). Times in the CSV are UTC; the chart uses Pacific time.

A busy index for Stanford's [Sherlock](https://www.sherlock.stanford.edu/) cluster.

- `cluster-busy`: command-line snapshot of CPU/GPU allocation, usable GPUs and queue pressure
- `publish.sh`: the one entry point; takes a sample, redraws the chart above and pushes both to GitHub
- `collect.py`, `plot.py`: the steps it runs
- `start.sh`, `stop.sh`, `status.sh`: control the 15-minute schedule
- `docs/`: static page that plots the history

The **Busy Index** is the share of available GPUs allocated to jobs, from 0 to 100.
Python 3.6+ standard library and plain JavaScript; no dependencies.

## Install

```bash
git clone https://github.com/chansigit/sherlock-pulse.git
mkdir -p ~/.local/bin
ln -s "$PWD/sherlock-pulse/cluster-busy" ~/.local/bin/cluster-busy   # any directory on your PATH
```

## Usage

```bash
cluster-busy          # tables + terminal bar charts
cluster-busy --json   # JSON only
```

Example chart (illustrative numbers; `█` allocated, `▒` free but unusable, `░` usable):

```
GPU allocation
  Whole cluster │██████████████████████████████████▒▒░░░░│  85% allocated, 100 / 1000 GPUs usable
```

## What the numbers mean

- **Allocation (`alloc_ratio`)**: resources held by jobs ÷ total.
- **Usable GPUs (`usable`)**: free GPUs on nodes that still have at least one free core and 8 GB of unallocated memory.
- **Unavailable nodes (`nodes_unavailable`)**: drained, down, rebooting, reserved, etc. Excluded from totals.
- **Queued (`queued`)**: cores/GPUs requested by pending jobs, with array tasks expanded. Held, dependency-blocked and not-yet-eligible jobs are skipped. Cluster rows count each job once; a job submitted to several partitions counts in each of them, so partition rows do not add up.

## Collecting history

`publish.sh` takes a sample, redraws the 7-day chart (`plot.py`) and pushes both to the `data` branch.

```bash
bash publish.sh   # one sample now
bash start.sh     # every 15 minutes from now on
bash status.sh    # schedule, next run, newest sample, GitHub sync
bash stop.sh      # end the schedule, keep the data
```

The schedule uses `scrontab` in Sherlock's `service` partition (1 core, 512 MB, a few seconds per run).
Jobs can start late, so samples and commits carry the time the data was actually collected, not the scheduled time.
Runs may overlap: a manual `publish.sh` next to the scheduled one simply adds another sample, and the two take turns publishing.
First-time setup, from the repository root:

```bash
git init -b data data
git -C data remote add origin <your repository URL>
git -C data config core.logAllRefUpdates false
```

To collect without publishing, run `collect.py` and `plot.py` yourself; their output stays in the git-ignored `data/` directory.
On GitHub Pages, the page reads `busy.csv` from this repository's `data` branch; until that exists it shows "No data available yet."

## Tests

```bash
./cluster-busy --test
python3 plot.py --test
node test.js
```

## Scheduler load

Each run makes one `scontrol`, one `sinfo` and one `squeue` call. Leave at least 60 seconds between runs.

## Other Slurm clusters

It relies on Sherlock conventions: `GPU_SKU:` node features, partitions named `gpu` and `normal`, and `gres/gpu` in TRES. Adjust these elsewhere.
