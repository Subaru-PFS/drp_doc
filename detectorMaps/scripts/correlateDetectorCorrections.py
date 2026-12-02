#!/usr/bin/env python
"""Correlate the detector corrections of different arms of each spectrograph

The r and m arms use the same detectors (with different dispersion optics),
so their detector corrections should be correlated; b uses different
detectors, and serves as a control. The correlation is computed over the
whole detector, within 150 pix of the CCD edges in x (where the epoxy blobs
are), and in the interior.

Example::

    python correlateDetectorCorrections.py detectorMap_candidate_PFS_*.fits
"""

import argparse
import re

import numpy as np

from pfs.drp.stella import DetectorMap

from plotDetectorCorrections import evaluate, getCorrection

PAIRS = (("r", "m"), ("b", "r"), ("b", "m"))
EDGE_WIDTH = 150  # pix


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("detectorMaps", nargs="+", help="detectorMap files")
    parser.add_argument("--step", type=int, default=8, help="Grid spacing (pix)")
    args = parser.parse_args()

    maps = {}
    for filename in args.detectorMaps:
        camera = re.search(r"_PFS_([brmn][1-4])_", filename).group(1)
        detectorMap = DetectorMap.readFits(filename)
        distortion = getCorrection(detectorMap)
        if distortion is not None:
            maps[camera] = evaluate(distortion, detectorMap.bbox, args.step)

    print("pair   all    edge   interior")
    for spectrograph in range(1, 5):
        for left, right in PAIRS:
            names = (f"{left}{spectrograph}", f"{right}{spectrograph}")
            if not all(name in maps for name in names):
                continue
            xx, yy, lhs, _ = maps[names[0]]
            rhs = maps[names[1]][2]
            xGrid = np.meshgrid(xx, yy)[0]
            width = xx[-1] - xx[0]
            edge = (
                (xGrid - xx[0] < EDGE_WIDTH)
                | (xx[-1] - xGrid < EDGE_WIDTH)
                | (np.abs(xGrid - xx[0] - 0.5 * width) < EDGE_WIDTH)
            )
            values = [
                np.corrcoef(lhs[select].ravel(), rhs[select].ravel())[0, 1]
                for select in (np.ones_like(edge), edge, ~edge)
            ]
            print(f"{names[0]}-{names[1]}  " + "  ".join(f"{value:+.2f}" for value in values))


if __name__ == "__main__":
    main()
