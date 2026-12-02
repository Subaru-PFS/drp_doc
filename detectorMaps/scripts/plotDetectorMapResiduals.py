#!/usr/bin/env python
"""Plot arc-line residuals about fitted detectorMaps for all cameras

Reads ``detectorMapLines`` and ``detectorMap_candidate`` from the butler (the
outputs of the ``detectorMap.yaml`` pipeline), selects the arc lines (not
traces) that were used in or reserved from the fit, and writes:

- ``detectorMapResiduals_dx.png``, ``detectorMapResiduals_dy.png``: the median
  residual in bins on the detector, for each camera (arm by spectrograph).
- ``detectorMapResiduals.csv``: per camera, the robust rms of the residuals of
  all lines and of the reserved lines.

Example::

    python plotDetectorMapResiduals.py /work/datastore u/price/pipe2d-1823/20261116-detectorMap figures
"""

import argparse
import csv
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from scipy.stats import binned_statistic_2d  # noqa: E402

from lsst.daf.butler import Butler  # noqa: E402

from pfs.drp.stella.referenceLine import ReferenceLineStatus  # noqa: E402

ARMS = ("b", "r", "m", "n")
SPECTROGRAPHS = (1, 2, 3, 4)
MUTED = "#52514e"
DIVERGING = LinearSegmentedColormap.from_list(
    "blueGrayRed", ["#184f95", "#2a78d6", "#f0efec", "#e34948", "#a32b2a"]
)
DETECTOR_SIZE = 4096


def robustRms(values):
    """Robust rms from the interquartile range"""
    values = values[np.isfinite(values)]
    if values.size == 0:
        return np.nan
    lower, upper = np.percentile(values, [25.0, 75.0])
    return 0.741 * (upper - lower)


def readResiduals(butler, arm, spectrograph):
    """Residuals of the fitted arc lines (not traces) about the fitted detectorMap

    Returns a `dict` of arrays for the lines used in or reserved from the fit.
    """
    dataId = dict(instrument="PFS", arm=arm, spectrograph=spectrograph)
    detectorMap = butler.get("detectorMap_candidate", dataId)
    lines = butler.get("detectorMapLines", dataId)
    status = np.asarray(lines.status)
    used = (status & ReferenceLineStatus.DETECTORMAP_USED) != 0
    reserved = (status & ReferenceLineStatus.DETECTORMAP_RESERVED) != 0
    select = (used | reserved) & (np.asarray(lines.description).astype(str) != "Trace")
    fiberId = np.asarray(lines.fiberId)[select].astype(np.int32)
    wavelength = np.asarray(lines.wavelength)[select].astype(float)
    model = detectorMap.findPoint(fiberId, wavelength)
    xx = np.asarray(lines.x)[select].astype(float)
    yy = np.asarray(lines.y)[select].astype(float)
    return dict(
        x=xx,
        y=yy,
        dx=xx - model[:, 0],
        dy=yy - model[:, 1],
        reserved=reserved[select] & ~used[select],
    )


def plotMaps(data, column, limit, binSize, path):
    """Plot the binned median residual for each camera"""
    fig, axes = plt.subplots(
        len(ARMS), len(SPECTROGRAPHS), figsize=(7.5, 8.0), sharex=True, sharey=True, squeeze=False
    )
    edges = np.arange(0, DETECTOR_SIZE + binSize, binSize)
    image = None
    for ii, arm in enumerate(ARMS):
        for jj, spec in enumerate(SPECTROGRAPHS):
            ax = axes[ii, jj]
            ax.grid(False)
            camera = f"{arm}{spec}"
            ax.set_title(camera, fontsize=8)
            if camera not in data:
                ax.text(0.5, 0.5, "n/a", transform=ax.transAxes, ha="center", va="center", color=MUTED)
                continue
            dd = data[camera]
            good = np.isfinite(dd[column])
            stat = binned_statistic_2d(
                dd["y"][good], dd["x"][good], dd[column][good], statistic="median", bins=[edges, edges]
            )
            count = binned_statistic_2d(
                dd["y"][good], dd["x"][good], dd[column][good], statistic="count", bins=[edges, edges]
            )
            values = np.where(count.statistic >= 5, stat.statistic, np.nan)
            image = ax.imshow(
                values,
                origin="lower",
                extent=(edges[0], edges[-1], edges[0], edges[-1]),
                cmap=DIVERGING,
                vmin=-limit,
                vmax=limit,
                interpolation="nearest",
            )
    for ax in axes[-1]:
        ax.set_xlabel("x (pix)", fontsize=8)
    for ax in axes[:, 0]:
        ax.set_ylabel("y (pix)", fontsize=8)
    for ax in axes.flat:
        ax.tick_params(labelsize=7)
    fig.tight_layout(rect=(0, 0, 0.9, 1))
    if image is not None:
        cax = fig.add_axes((0.91, 0.25, 0.02, 0.5))
        cbar = fig.colorbar(image, cax=cax)
        cbar.set_label(f"median {column} (pix)", fontsize=8)
        cbar.ax.tick_params(labelsize=7)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {path}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("repo", help="Butler repository")
    parser.add_argument("collection", help="Collection with detectorMapLines and detectorMap_candidate")
    parser.add_argument("outDir", help="Output directory")
    parser.add_argument("--binSize", type=int, default=128, help="Bin size (pix)")
    parser.add_argument("--limit", type=float, default=0.03, help="Colour scale limit (pix)")
    args = parser.parse_args()

    butler = Butler(args.repo, collections=args.collection)
    data = {}
    for arm in ARMS:
        for spectrograph in SPECTROGRAPHS:
            camera = f"{arm}{spectrograph}"
            try:
                data[camera] = readResiduals(butler, arm, spectrograph)
            except Exception as exc:
                print(f"Unable to read {camera}: {exc}")
    if not data:
        raise RuntimeError(f"No detectorMapLines in {args.collection}")
    os.makedirs(args.outDir, exist_ok=True)
    plotMaps(data, "dx", args.limit, args.binSize, os.path.join(args.outDir, "detectorMapResiduals_dx.png"))
    plotMaps(data, "dy", args.limit, args.binSize, os.path.join(args.outDir, "detectorMapResiduals_dy.png"))

    path = os.path.join(args.outDir, "detectorMapResiduals.csv")
    with open(path, "w", newline="") as fd:
        writer = csv.writer(fd)
        writer.writerow(
            ["camera", "numLines", "numReserved", "dxRms", "dyRms", "dxRmsReserved", "dyRmsReserved"]
        )
        for camera, dd in data.items():
            reserved = dd["reserved"]
            writer.writerow(
                [
                    camera,
                    reserved.size,
                    reserved.sum(),
                    f"{robustRms(dd['dx']):.4f}",
                    f"{robustRms(dd['dy']):.4f}",
                    f"{robustRms(dd['dx'][reserved]):.4f}",
                    f"{robustRms(dd['dy'][reserved]):.4f}",
                ]
            )
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
