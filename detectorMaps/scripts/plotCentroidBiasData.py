#!/usr/bin/env python
"""Plot the peak-to-centroid bias measured from arc lines

Reads the per-line differences between the ``SdssCentroid`` position and the
flux-weighted first moment of each arc line, written by
``centroid_bias_from_data.py`` (``centroid_bias_from_data_raw.npz``: arrays
``measuredX``, ``measuredY``, ``dx``, ``dy`` in pix), and plots the median
difference in bins over the detector, in x and y.

The first moment of a single line is noisy, and a few lines (e.g., near
y = 940 in r1) have large offsets, so the median is used rather than the mean.

Example::

    python plotCentroidBiasData.py centroid_bias_from_data_raw.npz figures/centroidBiasData_r1.png
"""

import argparse

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from scipy.stats import binned_statistic_2d  # noqa: E402

DIVERGING = LinearSegmentedColormap.from_list(
    "blueGrayRed", ["#184f95", "#2a78d6", "#f0efec", "#e34948", "#a32b2a"]
)
WIDTH = 4096
HEIGHT = 4176


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("data", help="npz file of per-line differences")
    parser.add_argument("output", help="Output figure")
    parser.add_argument("--numBins", type=int, default=12, help="Number of bins in each dimension")
    parser.add_argument("--minCount", type=int, default=20, help="Minimum number of lines in a bin")
    parser.add_argument("--limit", type=float, help="Colour scale limit (pix); default from the data")
    args = parser.parse_args()

    data = np.load(args.data)
    xx = data["measuredX"]
    yy = data["measuredY"]
    xEdges = np.linspace(0, WIDTH, args.numBins + 1)
    yEdges = np.linspace(0, HEIGHT, args.numBins + 1)

    maps = {}
    for column in ("dx", "dy"):
        values = data[column]
        good = np.isfinite(values)
        median = binned_statistic_2d(
            yy[good], xx[good], values[good], statistic="median", bins=[yEdges, xEdges]
        ).statistic
        count = binned_statistic_2d(
            yy[good], xx[good], values[good], statistic="count", bins=[yEdges, xEdges]
        ).statistic
        maps[column] = np.where(count >= args.minCount, median, np.nan)
        finite = maps[column][np.isfinite(maps[column])]
        print(
            f"{column}: {good.sum()} lines; bin medians {np.median(finite):+.4f} pix "
            f"(range {finite.min():+.4f} to {finite.max():+.4f})"
        )

    limit = args.limit
    if limit is None:
        allValues = np.abs(np.concatenate([mm[np.isfinite(mm)] for mm in maps.values()]))
        limit = max(0.01, np.ceil(np.max(allValues) / 0.01) * 0.01)

    fig, axes = plt.subplots(1, 2, figsize=(7.5, 4.3), sharey=True, layout="constrained")
    extent = (0, WIDTH, 0, HEIGHT)
    cmap = DIVERGING.copy()
    cmap.set_bad("#d9d8d4")
    for ax, column in zip(axes, ("dx", "dy")):
        ax.grid(False)
        image = ax.imshow(
            maps[column],
            origin="lower",
            extent=extent,
            aspect="auto",
            cmap=cmap,
            vmin=-limit,
            vmax=limit,
            interpolation="nearest",
        )
        ax.set_title(f"{column[1]}: SdssCentroid - first moment", fontsize=9)
        ax.set_xlabel("x (pix)", fontsize=8)
        ax.tick_params(labelsize=7)
    axes[0].set_ylabel("y (pix)", fontsize=8)
    cbar = fig.colorbar(image, ax=axes, orientation="horizontal", shrink=0.6, aspect=40)
    cbar.set_label("median difference (pix)", fontsize=8)
    cbar.ax.tick_params(labelsize=7)
    fig.savefig(args.output, dpi=200)
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
