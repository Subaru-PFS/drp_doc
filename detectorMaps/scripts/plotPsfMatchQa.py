#!/usr/bin/env python
"""Plot the psfMatchCalibs QA for a set of psfMatchCalibs runs

Reads the ``psfMatchCalibs_log`` datasets from the butler, for every
collection matching a pattern (one collection per psfMatchCalibs job; the
first component of the collection name after the common prefix is taken as
the epoch, e.g. ``.../20261116-psfMatch/e08-20260114/r`` gives
``e08-20260114``), and writes two figures:

- ``psfMatchShifts.png``: the peak shift measured by the PSF-matching kernel
  (after the warp, i.e., the change since the target's calib detectorMap was
  made) for each epoch and camera: the median over the detector, and its
  rms over the detector.
- ``psfMatchTarget.png``: the systematic error ("soften") of the lines and
  traces measured on the target exposure about the new detectorMap.

Example::

    python plotPsfMatchQa.py /work/datastore "u/price/pipe2d-1823/20261116-psfMatch/*/*" figures
"""

import argparse
import os
import re

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from lsst.daf.butler import Butler, CollectionType  # noqa: E402

ARMS = ("b", "r", "m", "n")
SPECTROGRAPHS = (1, 2, 3, 4)
SM_COLORS = {1: "#2a78d6", 2: "#eb6834", 3: "#1baf7a", 4: "#eda100"}
SM_MARKERS = {1: "o", 2: "s", 3: "^", 4: "D"}
TEXT = "#0b0b0b"
MUTED = "#52514e"
GRID = "#e4e3df"

plt.rcParams.update(
    {
        "font.size": 8,
        "axes.titlesize": 8,
        "axes.labelsize": 8,
        "legend.fontsize": 7,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "axes.edgecolor": MUTED,
        "axes.labelcolor": TEXT,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.dpi": 200,
    }
)


NUMBER = r"(-?[\d.]+|nan)"
KERNEL_SHIFT_RE = re.compile(rf"Kernel peak shifts: dx = {NUMBER} \+/- {NUMBER}, dy = {NUMBER} \+/- {NUMBER}")
TARGET_RE = re.compile(
    rf"Target measurements about new detectorMap: \d+/\d+ lines: "
    rf"x = {NUMBER} \+/- {NUMBER} \(soften {NUMBER}\), "
    rf"y = {NUMBER} \+/- {NUMBER} \(soften {NUMBER}\); "
    rf"\d+ traces: x = {NUMBER} \+/- {NUMBER} \(soften {NUMBER}\)"
)


def parseLog(records):
    """Extract the kernel shifts and target-check soften values from a log

    Returns a `dict`, empty if the log has no kernel shifts.
    """
    row = {}
    for record in records:
        match = KERNEL_SHIFT_RE.search(record.message)
        if match:
            row.update(
                zip(("kernelDx", "kernelDxRms", "kernelDy", "kernelDyRms"), map(float, match.groups()))
            )
        match = TARGET_RE.search(record.message)
        if match:
            values = list(map(float, match.groups()))
            row.update(
                targetLineDxSoften=values[2], targetLineDySoften=values[5], targetTraceDxSoften=values[8]
            )
    return row


def readLogs(butler, pattern):
    """Read the psfMatchCalibs logs for all collections matching a pattern

    Returns a `list` of `dict`, one per camera and job.
    """
    chains = sorted(butler.registry.queryCollections(pattern, collectionTypes=CollectionType.CHAINED))
    if not chains:
        raise RuntimeError(f"No collections match {pattern}")
    prefix = os.path.commonprefix(chains)
    prefix = prefix[: prefix.rfind("/") + 1]
    rows = []
    for chain in chains:
        epoch = chain[len(prefix) :].split("/")[0]
        run = butler.registry.getCollectionChain(chain)[0]  # The job's own output RUN
        for ref in butler.registry.queryDatasets("psfMatchCalibs_log", collections=run, instrument="PFS"):
            row = parseLog(butler.get(ref))
            if "kernelDx" not in row:
                continue
            row.update(epoch=epoch, camera=f"{ref.dataId['arm']}{ref.dataId['spectrograph']}")
            rows.append(row)
    return rows


def plotShifts(rows, epochs, path):
    """Plot the kernel peak shifts against epoch, for each arm"""
    fig, axes = plt.subplots(len(ARMS), 2, figsize=(7.5, 7.5), sharex=True)
    xIndex = {epoch: ii for ii, epoch in enumerate(epochs)}
    for ii, arm in enumerate(ARMS):
        for jj, axis in enumerate(("x", "y")):
            ax = axes[ii, jj]
            for spec in SPECTROGRAPHS:
                select = [row for row in rows if row["camera"] == f"{arm}{spec}"]
                if not select:
                    continue
                xx = np.array([xIndex[row["epoch"]] for row in select]) + 0.12 * (spec - 2.5)
                median = np.array([row[f"kernelD{axis}"] for row in select])
                rms = np.array([row[f"kernelD{axis}Rms"] for row in select])
                ax.errorbar(
                    xx,
                    median,
                    yerr=rms,
                    fmt=SM_MARKERS[spec],
                    ms=3,
                    color=SM_COLORS[spec],
                    elinewidth=1,
                    label=f"SM{spec}",
                )
            ax.axhline(0, color=MUTED, lw=0.5)
            ax.set_title(f"{arm}: d{axis}")
            if jj == 0:
                ax.set_ylabel("peak shift (pix)")
    axes[0, 0].legend(ncol=4, loc="upper left", frameon=False)
    for ax in axes[-1]:
        ax.set_xticks(range(len(epochs)))
        ax.set_xticklabels([epoch.split("-")[0] for epoch in epochs], rotation=90)
        ax.set_xlabel("epoch")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {path}")


def plotTarget(rows, path):
    """Plot the target-check soften values per camera"""
    columns = (
        ("targetLineDxSoften", "lines: x soften (pix)"),
        ("targetLineDySoften", "lines: y soften (pix)"),
        ("targetTraceDxSoften", "traces: x soften (pix)"),
    )
    cameras = [f"{arm}{spec}" for arm in ARMS for spec in SPECTROGRAPHS]
    fig, axes = plt.subplots(len(columns), 1, figsize=(7.5, 6.0), sharex=True)
    rng = np.random.default_rng(12345)
    for ax, (column, label) in zip(axes, columns):
        for ii, camera in enumerate(cameras):
            values = np.array([row[column] for row in rows if row["camera"] == camera], dtype=float)
            values = values[np.isfinite(values)]
            if values.size == 0:
                continue
            spec = int(camera[1])
            ax.plot(
                ii + rng.uniform(-0.2, 0.2, values.size),
                values,
                SM_MARKERS[spec],
                ms=2.5,
                color=SM_COLORS[spec],
                alpha=0.7,
            )
            ax.plot([ii - 0.3, ii + 0.3], [np.median(values)] * 2, color=TEXT, lw=1.5)
        ax.set_ylabel(label)
        ax.set_ylim(bottom=0)
    axes[-1].set_xticks(range(len(cameras)))
    axes[-1].set_xticklabels(cameras)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {path}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("repo", help="Butler repository")
    parser.add_argument("pattern", help="Pattern for psfMatchCalibs output collections")
    parser.add_argument("outDir", help="Output directory")
    args = parser.parse_args()
    rows = readLogs(Butler(args.repo), args.pattern)
    epochs = sorted({row["epoch"] for row in rows})
    os.makedirs(args.outDir, exist_ok=True)
    plotShifts(rows, epochs, os.path.join(args.outDir, "psfMatchShifts.png"))
    plotTarget(rows, os.path.join(args.outDir, "psfMatchTarget.png"))


if __name__ == "__main__":
    main()
