#!/usr/bin/env python
"""Map the change in peak-to-centroid bias for a PSF-matching kernel

For a ``psfMatchKernel`` (from psfMatchCalibs) and the reference ``imagePsf``,
calculate over a grid of (fiberId, row) on the detector:

- the centroid shift: minus the first moment of the kernel;
- the change in the peak-to-centroid bias: the bias of the PSF convolved with
  the kernel, minus the bias of the PSF;
- the peak shift: the sum of the two.

This is the calculation that ``PsfMatchCalibsTask`` makes (with
``calculatePeakShifts``), using the default ``centroidLines`` configuration.
Writes a figure, and prints statistics.

Example::

    python plotBiasChange.py ~/pfs/butlerLocal u/price/pipe2d-1823/20261116-psfMatch/e23-20260126/r \\
        --arm r --spectrograph 1 --reference 148258 --target 139723 \\
        --output figures/biasChange_r1.png
"""

import argparse

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from lsst.daf.butler import Butler  # noqa: E402

from pfs.drp.stella.centroidLines import CentroidLinesConfig  # noqa: E402
from pfs.drp.stella.psfMatchCalibs import calculatePeakShifts  # noqa: E402
from pfs.drp.stella.utils.psf import makeGaussianPsf  # noqa: E402

MUTED = "#52514e"
DIVERGING = LinearSegmentedColormap.from_list(
    "blueGrayRed", ["#184f95", "#2a78d6", "#f0efec", "#e34948", "#a32b2a"]
)


def robustRms(values):
    """Robust rms from the interquartile range"""
    values = values[np.isfinite(values)]
    lower, upper = np.percentile(values, [25.0, 75.0])
    return 0.741 * (upper - lower)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("repo", help="Butler repository")
    parser.add_argument("collection", help="Collection with psfMatchKernel and *_forVisit")
    parser.add_argument("--arm", required=True)
    parser.add_argument("--spectrograph", type=int, required=True)
    parser.add_argument("--reference", type=int, required=True, help="Reference visit")
    parser.add_argument("--target", type=int, required=True, help="Target visit")
    parser.add_argument("--numFibers", type=int, default=30, help="Number of fibers in grid")
    parser.add_argument("--numRows", type=int, default=30, help="Number of rows in grid")
    parser.add_argument("--output", default="biasChange.png", help="Output figure")
    args = parser.parse_args()

    butler = Butler(args.repo, collections=args.collection)
    dataId = dict(instrument="PFS", arm=args.arm, spectrograph=args.spectrograph)
    kernel = butler.get("psfMatchKernel", dataId, visit=args.target)
    psf = butler.get("imagePsf_forVisit", dataId, visit=args.reference)
    detectorMap = butler.get("detectorMap_forVisit", dataId, visit=args.reference)

    fiberId = detectorMap.fiberId
    fiberId = np.unique(fiberId[np.linspace(0, fiberId.size - 1, args.numFibers).astype(int)])
    bbox = detectorMap.bbox
    rows = np.linspace(bbox.getMinY() + 20, bbox.getMaxY() - 20, args.numRows)
    ff, yy = np.meshgrid(fiberId, rows)
    xx = np.array([detectorMap.getXCenter(int(fiber), float(row)) for fiber, row in zip(ff.flat, yy.flat)])
    yy = yy.flatten()
    good = np.isfinite(xx) & (xx > bbox.getMinX() + 20) & (xx < bbox.getMaxX() - 20)
    xx, yy = xx[good], yy[good]

    config = CentroidLinesConfig()
    shifts = calculatePeakShifts(
        kernel,
        psf,
        xx,
        yy,
        footprintHeight=config.footprintHeight,
        footprintWidth=config.footprintWidth,
        centroidControl=config.centroider.makeControl(),
        peakSearch=config.peakSearch,
        centroidPsf=makeGaussianPsf(config.fwhm, config.kernelSize),
    )
    quantities = {
        "centroid shift": (shifts.dxCentroid, shifts.dyCentroid),
        "bias change": (shifts.dx - shifts.dxCentroid, shifts.dy - shifts.dyCentroid),
        "peak shift": (shifts.dx, shifts.dy),
    }

    # One color scale per row (x, y), shared by the three panels, so the panels can be compared by eye
    fig, axes = plt.subplots(2, 3, figsize=(7.5, 5.2), sharex=True, sharey=True)
    for ii, axis in enumerate("xy"):
        medians = {name: np.nanmedian(values[ii]) for name, values in quantities.items()}
        limit = max(
            0.01, max(3 * robustRms(values[ii] - medians[name]) for name, values in quantities.items())
        )
        for jj, (name, values) in enumerate(quantities.items()):
            ax = axes[ii, jj]
            ax.grid(False)
            value = values[ii]
            median = medians[name]
            rms = robustRms(value)
            print(
                f"{name} d{axis}: median {median:+.4f}, robust rms {rms:.4f}, "
                f"range {np.nanmin(value):+.4f}..{np.nanmax(value):+.4f} pix"
            )
            image = ax.scatter(
                xx, yy, c=value - median, s=6, cmap=DIVERGING, vmin=-limit, vmax=limit, marker="s"
            )
            ax.set_title(f"{name} d{axis}\nmedian {median:+.3f}, rms {rms:.3f} pix", fontsize=7)
            ax.tick_params(labelsize=6)
            ax.set_aspect("equal")
        cbar = fig.colorbar(image, ax=list(axes[ii]), fraction=0.03, pad=0.02)
        cbar.set_label(f"d{axis} (pix)", fontsize=7)
        cbar.ax.tick_params(labelsize=6)
    for ax in axes[-1]:
        ax.set_xlabel("x (pix)", fontsize=7)
    for ax in axes[:, 0]:
        ax.set_ylabel("y (pix)", fontsize=7)
    camera = f"{args.arm}{args.spectrograph}"
    fig.suptitle(f"{camera}: reference {args.reference}, target {args.target} (median removed)", fontsize=8)
    fig.savefig(args.output, dpi=200, bbox_inches="tight")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
