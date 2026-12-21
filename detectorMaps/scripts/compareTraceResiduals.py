#!/usr/bin/env python
"""Compare the x residuals of arc lines and traces about a fitted detectorMap

Reads ``detectorMapLines`` and ``detectorMap_candidate`` from the butler for a
single camera, and selects the lines and traces used in or reserved from the
fit. Arc-line residuals are measured at the line's fiberId and wavelength;
trace residuals at the trace's fiberId and row (``getXCenter``). Writes:

- ``traceResiduals_<camera>.png``: the median x residual in bins for the arc
  lines, the traces, and their difference (arcs minus traces), with the
  median over each column of bins below.
- statistics printed to stdout: per-set median, and the rms over bins after
  removing the median.

Example::

    python compareTraceResiduals.py /work/datastore u/price/pipe2d-1823/20261218-detectorMap30 r 1 figures
"""

import argparse
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from scipy.stats import binned_statistic_2d  # noqa: E402

from lsst.daf.butler import Butler  # noqa: E402

from pfs.drp.stella.referenceLine import ReferenceLineStatus  # noqa: E402

DIVERGING = LinearSegmentedColormap.from_list(
    "blueGrayRed", ["#184f95", "#2a78d6", "#f0efec", "#e34948", "#a32b2a"]
)
DETECTOR_SIZE = 4096
MIN_COUNT = 5


def readResiduals(butler, arm, spectrograph):
    """Read x residuals of arc lines and traces

    Returns
    -------
    residuals : `dict` [`str`, `dict` [`str`, `numpy.ndarray`]]
        For ``lines`` and ``traces``: arrays ``x``, ``y``, ``dx``,
        ``reserved``.
    """
    dataId = dict(instrument="PFS", arm=arm, spectrograph=spectrograph)
    detectorMap = butler.get("detectorMap_candidate", dataId)
    lines = butler.get("detectorMapLines", dataId)
    status = np.asarray(lines.status)
    used = (status & ReferenceLineStatus.DETECTORMAP_USED) != 0
    reserved = (status & ReferenceLineStatus.DETECTORMAP_RESERVED) != 0
    isTrace = np.asarray(lines.description).astype(str) == "Trace"
    fiberId = np.asarray(lines.fiberId).astype(np.int32)
    wavelength = np.asarray(lines.wavelength).astype(float)
    xx = np.asarray(lines.x).astype(float)
    yy = np.asarray(lines.y).astype(float)

    result = {}
    for name, select in (("lines", ~isTrace), ("traces", isTrace)):
        select = select & (used | reserved)
        if name == "lines":
            model = detectorMap.findPoint(fiberId[select], wavelength[select])[:, 0]
        else:
            model = detectorMap.getXCenter(fiberId[select], yy[select])
        result[name] = dict(
            x=xx[select],
            y=yy[select],
            dx=xx[select] - model,
            reserved=reserved[select] & ~used[select],
        )
        print(f"{name}: {select.sum()} points ({result[name]['reserved'].sum()} reserved)")
    return result


def binMedian(data, edges):
    """Median x residual in bins, NaN where there are too few points"""
    good = np.isfinite(data["dx"])
    stat = binned_statistic_2d(
        data["y"][good], data["x"][good], data["dx"][good], statistic="median", bins=[edges, edges]
    )
    count = binned_statistic_2d(
        data["y"][good], data["x"][good], data["dx"][good], statistic="count", bins=[edges, edges]
    )
    return np.where(count.statistic >= MIN_COUNT, stat.statistic, np.nan)


def describe(name, values):
    """Print the median and the rms over bins about the median"""
    values = values[np.isfinite(values)]
    median = np.median(values)
    rms = np.sqrt(np.mean((values - median) ** 2))
    lower, upper = np.percentile(values, [1, 99])
    print(
        f"{name}: {values.size} bins; median {median:+.4f} pix; rms about median {rms:.4f} pix; "
        f"1-99% range {lower:+.4f} to {upper:+.4f} pix"
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("repo", help="Butler repository")
    parser.add_argument("collection", help="Collection with detectorMapLines and detectorMap_candidate")
    parser.add_argument("arm", help="Arm (b, r, m, n)")
    parser.add_argument("spectrograph", type=int, help="Spectrograph (1-4)")
    parser.add_argument("outDir", help="Output directory")
    parser.add_argument("--binSize", type=int, default=128, help="Bin size (pix)")
    parser.add_argument("--limit", type=float, default=0.05, help="Colour scale limit (pix)")
    args = parser.parse_args()

    camera = f"{args.arm}{args.spectrograph}"
    butler = Butler(args.repo, collections=args.collection)
    data = readResiduals(butler, args.arm, args.spectrograph)

    edges = np.arange(0, DETECTOR_SIZE + args.binSize, args.binSize)
    centers = 0.5 * (edges[:-1] + edges[1:])
    maps = {
        "arc lines": binMedian(data["lines"], edges),
        "traces": binMedian(data["traces"], edges),
    }
    maps["arc lines - traces"] = maps["arc lines"] - maps["traces"]
    for name, values in maps.items():
        describe(name, values)

    fig, axes = plt.subplots(
        2, 3, figsize=(10.0, 5.5), sharex=True, gridspec_kw=dict(height_ratios=[3, 1]), squeeze=False
    )
    for ax, (name, values) in zip(axes[0], maps.items()):
        ax.grid(False)
        image = ax.imshow(
            values,
            origin="lower",
            extent=(edges[0], edges[-1], edges[0], edges[-1]),
            cmap=DIVERGING,
            vmin=-args.limit,
            vmax=args.limit,
            interpolation="nearest",
        )
        ax.set_title(f"{camera}: {name}", fontsize=9)
        ax.set_ylabel("y (pix)", fontsize=8)
        ax.tick_params(labelsize=7)
    for ax, values in zip(axes[1], maps.values()):
        ax.plot(centers, np.nanmedian(values, axis=0), color="#2a78d6", lw=2)
        ax.axhline(0.0, color="#52514e", lw=1)
        ax.set_xlabel("x (pix)", fontsize=8)
        ax.set_ylabel("median dx (pix)", fontsize=8)
        ax.tick_params(labelsize=7)
    fig.tight_layout(rect=(0, 0, 0.92, 1))
    cax = fig.add_axes((0.93, 0.4, 0.015, 0.5))
    cbar = fig.colorbar(image, cax=cax)
    cbar.set_label("median dx (pix)", fontsize=8)
    cbar.ax.tick_params(labelsize=7)

    os.makedirs(args.outDir, exist_ok=True)
    path = os.path.join(args.outDir, f"traceResiduals_{camera}.png")
    fig.savefig(path, dpi=200, bbox_inches="tight")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
