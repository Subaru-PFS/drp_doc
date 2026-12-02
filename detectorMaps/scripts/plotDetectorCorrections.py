#!/usr/bin/env python
"""Plot the empirical detector corrections (BSplineDistortion) of detectorMaps

The detectorMaps are read from files (e.g., ``detectorMap_candidate`` or
``detectorMap_calib`` retrieved from the butler); the camera is taken from the
filename (``..._PFS_<arm><spectrograph>_...``). The x distortion of the
``BSplineDistortion`` in the ``DetectorModel`` of each ``OpticalModelDetectorMap``
is plotted on a grid of arm (rows) by spectrograph (columns), and summary
statistics are written as CSV.

Example::

    python plotDetectorCorrections.py detectorMap_candidate_PFS_*.fits \\
        --output figures/detectorCorrections.png --stats figures/detectorCorrections.csv
"""

import argparse
import csv
import re

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from pfs.drp.stella import DetectorMap  # noqa: E402
from pfs.drp.stella.BSplineDistortionContinued import BSplineDistortion  # noqa: E402

ARMS = ("b", "r", "m", "n")
SPECTROGRAPHS = (1, 2, 3, 4)
MUTED = "#52514e"
DIVERGING = LinearSegmentedColormap.from_list(
    "blueGrayRed", ["#184f95", "#2a78d6", "#f0efec", "#e34948", "#a32b2a"]
)


def getCorrection(detectorMap):
    """Return the BSplineDistortion of a detectorMap's DetectorModel, or None"""
    for distortion in detectorMap.getDetectorModel().getDistortions():
        if isinstance(distortion, BSplineDistortion):
            return distortion
    return None


def evaluate(distortion, bbox, step):
    """Evaluate the x and y distortion on a grid

    Returns xx, yy (1D grid coordinates) and dx, dy (2D, indexed [y, x]).
    """
    xx = np.arange(bbox.getMinX(), bbox.getMaxX() + 1, step, dtype=float)
    yy = np.arange(bbox.getMinY(), bbox.getMaxY() + 1, step, dtype=float)
    xGrid, yGrid = np.meshgrid(xx, yy)
    dx = np.zeros_like(xGrid)
    dy = np.zeros_like(xGrid)
    boundaries = np.concatenate(([-np.inf], distortion.getXBoundaries(), [np.inf]))
    for ii, (xSpline, ySpline) in enumerate(zip(distortion.getXSplines(), distortion.getYSplines())):
        select = (xGrid >= boundaries[ii]) & (xGrid < boundaries[ii + 1])
        if not xSpline.isEmpty():
            dx[select] = xSpline(xGrid[select], yGrid[select])
        if not ySpline.isEmpty():
            dy[select] = ySpline(xGrid[select], yGrid[select])
    return xx, yy, dx, dy


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("detectorMaps", nargs="+", help="detectorMap files")
    parser.add_argument("--output", default="detectorCorrections.png", help="Output figure")
    parser.add_argument("--stats", help="Output CSV of statistics")
    parser.add_argument("--step", type=int, default=8, help="Grid spacing (pix)")
    parser.add_argument("--limit", type=float, default=0.1, help="Colour scale limit (pix)")
    args = parser.parse_args()

    corrections = {}
    for filename in args.detectorMaps:
        match = re.search(r"_PFS_([brmn][1-4])_", filename)
        if not match:
            raise RuntimeError(f"Can't determine camera from {filename}")
        camera = match.group(1)
        detectorMap = DetectorMap.readFits(filename)
        distortion = getCorrection(detectorMap)
        if distortion is None:
            print(f"{camera}: no detector correction")
            continue
        corrections[camera] = evaluate(distortion, detectorMap.bbox, args.step)

    rows = []
    fig, axes = plt.subplots(
        len(ARMS), len(SPECTROGRAPHS), figsize=(7.5, 8.0), sharex=True, sharey=True, squeeze=False
    )
    image = None
    for ii, arm in enumerate(ARMS):
        for jj, spectrograph in enumerate(SPECTROGRAPHS):
            ax = axes[ii, jj]
            camera = f"{arm}{spectrograph}"
            ax.grid(False)
            if camera not in corrections:
                ax.text(0.5, 0.5, "n/a", transform=ax.transAxes, ha="center", va="center", color=MUTED)
                ax.set_title(camera)
                continue
            xx, yy, dx, dy = corrections[camera]
            image = ax.imshow(
                dx,
                origin="lower",
                extent=(xx[0], xx[-1], yy[0], yy[-1]),
                cmap=DIVERGING,
                vmin=-args.limit,
                vmax=args.limit,
                interpolation="nearest",
            )
            rms = np.sqrt(np.mean(dx**2))
            ax.set_title(f"{camera}: rms {rms:.3f} pix", fontsize=8)
            rows.append(
                dict(
                    camera=camera,
                    dxRms=rms,
                    dxMin=dx.min(),
                    dxMax=dx.max(),
                    dxAbs99=np.percentile(np.abs(dx), 99),
                    dyRms=np.sqrt(np.mean(dy**2)),
                )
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
        cbar.set_label("x correction (pix)", fontsize=8)
        cbar.ax.tick_params(labelsize=7)
    fig.savefig(args.output, dpi=200, bbox_inches="tight")
    print(f"Wrote {args.output}")

    for row in rows:
        print(
            f"{row['camera']}: dx rms {row['dxRms']:.4f}, range {row['dxMin']:+.3f}..{row['dxMax']:+.3f}, "
            f"99% |dx| {row['dxAbs99']:.3f} pix"
        )
    if args.stats:
        with open(args.stats, "w", newline="") as fd:
            writer = csv.DictWriter(fd, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        key: (f"{value:.4f}" if isinstance(value, float) else value)
                        for key, value in row.items()
                    }
                )
        print(f"Wrote {args.stats}")


if __name__ == "__main__":
    main()
