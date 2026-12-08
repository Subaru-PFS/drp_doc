Quality of the detectorMap fits
===============================

We fit detectorMaps for all 16 cameras from the Run 30 detectorMap sequence
(visits 148302..148332 for b, r and n; 148334..148348 for m),
using arcs of all the lamps (Ar, Ne, Kr, Xe, HgCd and He)
and the quartz exposures,
with slit offsets and the detector correction
(the ``detectorMap.yaml`` pipeline with default configuration;
see :doc:`running` for the commands).
The n arm went through ISR afresh, with cosmic-ray masking;
for the optical cameras, the ISR products were reused from the ``drpActor/reductions`` collection,
since not much has changed in the optical ISR.
These fits were made before the trace centroids were corrected to the frame of the line peaks
(:ref:`the trace correction <traceCorrection>`);
the correction reduces the small (up to about 0.03 pix) large-scale x residuals
of the arc lines described below (:ref:`the offset between lines and traces <lineTraceOffset>`).


Fit statistics
--------------

:numref:`tableDetectorMapFits` gives the statistics of the final fit for each camera.
x includes both the arc lines and the traces
(which dominate the number of measurements);
y includes only the arc lines.

.. _tableDetectorMapFits:

.. list-table:: Fit statistics for the Run 30 detectorMaps.
   The rms values include the measurement noise;
   the soften values exclude it (see :doc:`introduction`).
   The y soften is also converted to a velocity.
   "Traces" and "Lines" are the numbers of trace points and arc lines in the final fit.
   :header-rows: 1
   :widths: 10 11 11 11 11 13 12 12

   * - Camera
     - x rms (pix)
     - y rms (pix)
     - x soften (pix)
     - y soften (pix)
     - y soften (km/s)
     - Traces (millions)
     - Lines (thousands)
   * - b1
     - 0.016
     - 0.020
     - 0.000
     - 0.021
     - 0.83
     - 20.85
     - 71
   * - b2
     - 0.019
     - 0.022
     - 0.000
     - 0.025
     - 0.98
     - 20.42
     - 77
   * - b3
     - 0.017
     - 0.018
     - 0.000
     - 0.017
     - 0.67
     - 20.89
     - 75
   * - b4
     - 0.018
     - 0.020
     - 0.000
     - 0.021
     - 0.83
     - 20.62
     - 71
   * - r1
     - 0.012
     - 0.016
     - 0.000
     - 0.015
     - 0.48
     - 22.38
     - 182
   * - r2
     - 0.012
     - 0.015
     - 0.000
     - 0.012
     - 0.39
     - 22.73
     - 182
   * - r3
     - 0.012
     - 0.014
     - 0.000
     - 0.010
     - 0.32
     - 22.69
     - 167
   * - r4
     - 0.012
     - 0.016
     - 0.000
     - 0.015
     - 0.48
     - 22.21
     - 179
   * - m1
     - 0.024
     - 0.020
     - 0.003
     - 0.016
     - 0.28
     - 7.41
     - 111
   * - m2
     - 0.022
     - 0.023
     - 0.000
     - 0.020
     - 0.35
     - 7.43
     - 106
   * - m3
     - 0.022
     - 0.022
     - 0.000
     - 0.019
     - 0.34
     - 7.59
     - 105
   * - m4
     - 0.026
     - 0.024
     - 0.007
     - 0.018
     - 0.32
     - 7.46
     - 112
   * - n1
     - 0.013
     - 0.026
     - 0.005
     - 0.041
     - 0.91
     - 21.40
     - 96
   * - n2
     - 0.014
     - 0.023
     - 0.004
     - 0.036
     - 0.80
     - 22.50
     - 94
   * - n3
     - 0.018
     - 0.021
     - 0.010
     - 0.028
     - 0.62
     - 21.48
     - 83
   * - n4
     - 0.016
     - 0.022
     - 0.010
     - 0.040
     - 0.89
     - 21.78
     - 93

The main points are:

* **x:** the soften is zero for all b and r cameras, and for m2 and m3;
  it is at most 0.007 pix for m1 and m4,
  and 0.004--0.010 pix for n.
* **y:** the soften is 0.010--0.015 pix for r (0.3--0.5 km/s),
  0.016--0.020 pix for m (about 0.3 km/s),
  0.017--0.025 pix for b (0.7--1.0 km/s),
  and 0.028--0.041 pix for n (0.6--0.9 km/s).

The y residuals in n are dominated by line-to-line offsets
that are largely common to all four spectrographs
(robust rms between lines of 0.033--0.037 pix, compared with 0.038--0.042 pix within lines),
so they come from the reference wavelengths of the lines rather than the model.
These appear as horizontal bands in :numref:`figResidualsDy`.

:numref:`figResidualsDx` and :numref:`figResidualsDy` map the residuals of the arc lines
over the detector.
The robust rms of the residuals is
0.021--0.027 pix in x for b, r and m, and 0.036--0.040 pix for n;
and in y, 0.026--0.031 pix for r and m, 0.040--0.044 pix for b, and 0.049--0.054 pix for n.
The lines reserved from the fit have the same rms (to within 0.002 pix),
so the fit is not overfitting.

* **x:** the b and n maps are mostly noise and row-to-row bands,
  except that n4 is offset by about -0.01 to -0.02 pix over most of the detector.
  r has a pattern of up to about ±0.03 pix from left to right, strongest in the corners,
  and m is offset by about +0.02 pix over most of the detector (less at the bottom left).
* **y:** b has strong per-line bands (up to about +0.03 pix) at the same rows in all four spectrographs,
  like those in n, which likely account for the larger y rms in b.
  r and m have row bands and some patches,
  e.g., about +0.03 pix near the top (y around 3500) of r1, r2 and r4,
  and -0.03 pix at the top of m3.

.. _lineTraceOffset:

**Offset between lines and traces.**
The large-scale x structure in r and m is an offset between the arc lines and the traces,
not an error in the model.
The traces outnumber the lines by about 120 to 1 in r1 (and 70--300 to 1 in the other cameras),
so the fit follows the traces:
for r1 (:numref:`figTraceResiduals`), the binned trace residuals are flat (0.003 pix rms),
while the arc lines show a gradient across the detector
(0.010 pix rms, with extremes of about ±0.03 pix in the corners).
The two are centroided differently:
the lines on the 2D image, and the traces row by row,
which sums the PSF over y.
Where the PSF's asymmetry in x varies with y, the two peaks differ,
and the difference calculated from the imagePsf has the same pattern as the observed offset.
The offset is small (up to about 0.03 pix)
and affects only x, which matters much less than y for the wavelength calibration.
Nevertheless, we have addressed it by correcting the trace centroids
to the frame of the line peaks using the imagePsf (see :ref:`the trace correction <traceCorrection>`),
which reduces the rms for r1 from 0.010 to 0.0075 pix.
The fits, figures and tables in this document were made before this correction.

.. _figResidualsDx:

.. figure:: figures/detectorMapResiduals_dx.png
   :width: 100%

   Median x residual of the arc lines (used and reserved) about the fitted detectorMap,
   in 128 × 128 pix bins with at least 5 lines, for each camera.
   No overall offset has been removed.

.. _figResidualsDy:

.. figure:: figures/detectorMapResiduals_dy.png
   :width: 100%

   As for :numref:`figResidualsDx`, but for the y residual.
   The horizontal bands in n (and likely b) are per-line offsets common to all spectrographs:
   errors in the reference wavelengths.

.. _figTraceResiduals:

.. figure:: figures/traceResiduals_r1.png
   :width: 100%

   Median x residual of the arc lines (left), the traces (center)
   and their difference (right) about the fitted r1 detectorMap,
   in 128 × 128 pix bins, before the trace correction.
   The lower panels show the median over each column of bins.


Detector corrections
--------------------

:numref:`figDetectorCorrections` shows the detector correction
(the x component of the ``BSplineDistortion``) for each camera.

The corrections have an rms over the detector of 0.012--0.021 pix for the optical cameras
(largest in b) and 0.008--0.010 pix for n,
with 99% of the detector within ±0.05--0.07 pix (optical) and ±0.03--0.05 pix (n).
The largest values (up to about 0.18 pix) are at the edges of the CCDs.

The structure along the edges of each CCD
(the outer edges in x and either side of the chip gap)
is due to the well-known "epoxy blobs".
These are the main reason for the detector correction,
and the reason that the knots are more closely spaced near the edges of the CCDs.
Other features include broad patches of ±0.03--0.05 pix in the interior, especially in b
(in b2 they form a pattern of blocks,
which may be the same feature as the grid pattern in the b2 quartz traces in Run 26;
see :doc:`run26`),
and, in n, a horizontal feature near the middle rows and ripples along the bottom edge.

The r and m arms use the same detectors, with different dispersion optics,
so their corrections should agree,
even though they are fit to independent data.
They do (:numref:`tableCorrectionCorrelation`):
the r and m corrections of each spectrograph are correlated at 0.57--0.72 over the whole detector,
and 0.71--0.88 near the edges of the CCDs,
while the b corrections (from different detectors) are uncorrelated or only weakly correlated with either
(at most 0.26 over the whole detector, for b2-m2).

.. _tableCorrectionCorrelation:

.. list-table:: Correlation between the detector corrections (x) of different arms of the same
   spectrograph, over the whole detector, within 150 pix of the edges of the CCDs,
   and in the interior.
   The r and m arms share their detectors; b is a control.
   :header-rows: 1
   :widths: 25 25 25 25

   * - Arms
     - All
     - Edges
     - Interior
   * - r1-m1
     - +0.65
     - +0.71
     - +0.54
   * - b1-r1
     - +0.05
     - +0.07
     - +0.06
   * - b1-m1
     - -0.03
     - +0.01
     - -0.07
   * - r2-m2
     - +0.59
     - +0.73
     - +0.47
   * - b2-r2
     - -0.05
     - +0.15
     - -0.15
   * - b2-m2
     - +0.26
     - +0.28
     - +0.26
   * - r3-m3
     - +0.72
     - +0.88
     - +0.47
   * - b3-r3
     - +0.05
     - +0.11
     - +0.01
   * - b3-m3
     - +0.05
     - +0.05
     - +0.05
   * - r4-m4
     - +0.57
     - +0.80
     - +0.33
   * - b4-r4
     - +0.03
     - +0.03
     - +0.03
   * - b4-m4
     - +0.14
     - +0.09
     - +0.20

.. _figDetectorCorrections:

.. figure:: figures/detectorCorrections.png
   :width: 100%

   The detector correction (x) for each camera, in pix.
   The rms over the detector is given in each title.
   The correction is fit to the quartz-trace residuals,
   with the per-fiber median and a linear gradient removed
   (these are degenerate with the slit offsets and the optics distortion).
