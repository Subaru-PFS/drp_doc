Checks and expected values
==========================

Here we outline the checks to make at each stage, and the values to expect.
For the reference calibrations, the Run 30 values are normal.
Propagated calibrations add some noise;
the values for Run 26 (:doc:`run26`) show how much.
Soften values are lower limits on the systematic error (:doc:`introduction`).
The scripts named are in ``drp_doc/detectorMaps/scripts``;
each has an example command in its docstring.


.. _checksImagePsf:

imagePsf
--------

From the log and the QA plots of ``fitImagePsf`` (Run 30 values):

* **PSF size** ("Fitted PSF (r1) size: ..."; the determinant radius at the average position):
  1.20--1.26 pix, similar for the spectrographs of each arm.
* **Candidates:** 860--997 selected per camera (the maximum is 1000), of which 436--792 used.
  The log reports how many came from dense exposures (HgCd in b, Ar and Xe in n).
  These values are from a fit without the Xe arc in n.
* **Outliers rejected:** 3--140 per camera, most in b.
* **QA plots** (``imagePsfQualityPlot``, ``imagePsfSpatialPlot``, ``imagePsfResidual``):
  the :math:`\chi^2` of reserved candidates should match that of the used ones
  (reserve some with ``-c fitImagePsf:reserve.fraction=0.1 -c fitImagePsfQa:reserve.fraction=0.1``);
  the stacked residual should have no structure
  (gray pixels are masked in most stamps, e.g., where the neighboring fibers are);
  the maps of FWHM and ellipticity should be smooth;
  and the residual images should show no structure the model misses.


.. _checksDetectorMap:

detectorMap
-----------

**Fit statistics,** from the log and the task metadata of ``fitDetectorMap``
(``final*``, ``finalLines*``, ``finalTraces*``, ``reserved*`` and ``reservedAll*``).
x combines the arc lines and the traces, and is dominated by the traces;
y has only the arc lines.

.. list-table:: Fit statistics of the Run 30 detectorMaps, by arm.
   The rms values are inverse-variance weighted after clipping, and include the measurement noise.
   :header-rows: 1
   :widths: 8 14 14 14 18 16 16

   * - Arm
     - x rms (pix)
     - y rms (pix)
     - x soften (pix)
     - y soften (pix; km/s)
     - Traces (millions)
     - Lines (thousands)
   * - b
     - 0.016--0.019
     - 0.018--0.022
     - 0
     - 0.016--0.022; 0.6--0.9
     - 20.4--20.9
     - 64--66
   * - r
     - 0.012
     - 0.013--0.016
     - 0
     - 0.010--0.015; 0.3--0.5
     - 22.2--22.8
     - 147--165
   * - m
     - 0.021--0.024
     - 0.019--0.022
     - 0--0.005
     - 0.013--0.018; 0.2--0.3
     - 7.4--7.6
     - 84--91
   * - n
     - 0.013--0.019
     - 0.018--0.023
     - 0.004--0.010
     - 0.026--0.040; 0.6--0.9
     - 21.4--22.5
     - 80--93

Also expect:

* The **reserved lines** (10% of the lines, held out of the fit)
  have the same robust rms as the lines used, to within 0.002 pix.
* **Rejection:** 9--15% of the lines in b, 17--28% in r, 17--23% in m and 11--13% in n;
  0.1--0.4% of the trace points in b and r, 0.6--1.1% in n and 1.0--1.6% in m.
  The unclipped y soften of the reserved lines (``reservedAll*``)
  is 0.02--0.09 pix in b, m and n, and about 0.2 pix in r.
* In **every b camera** the solver warns that it truncates the y fit (to rank 38 of 39):
  the arc lines in b barely constrain one mode. This doesn't happen in the other arms.
* The **trace correction** is reported in the log of ``measureCentroids``
  ("Corrected trace centroids to the line frame using the PSF: median ..., rms ..., range ..."),
  with the number of grid points replaced where the PSF model is unreliable.
  Corrections are typically 0.01 pix rms and at most a few hundredths of a pixel;
  a correction over 0.2 pix comes from a broken PSF model and is replaced.

**Residual maps** (:numref:`figResidualsDx`, :numref:`figResidualsDy`).
The median residual of the arc lines (used and reserved, from ``detectorMapLines``)
in 128 × 128 pix bins, made with ``scripts/plotDetectorMapResiduals.py``.
Normal structure:

* x: each camera within ±0.006 pix overall;
  b and n mostly noise and per-line bands, with a few patches of 0.02--0.03 pix;
  r and m a left-to-right pattern of ±0.01--0.02 pix, strongest in the corners
  (see *Lines against traces*, below).
* y: horizontal bands at the same rows in all four spectrographs
  (up to ±0.08 pix in b and n, ±0.04 pix in m)
  are being investigated (PIPE2D-2069), but are not in the detectorMap.
  Structure that differs between spectrographs is missing model freedom.

**Lines against traces** (:numref:`figTraceResiduals`;
``scripts/compareTraceResiduals.py``).
The binned x residuals of the traces should be flat (0.001 pix rms in r1),
and the difference between lines and traces small
(0.008 pix rms in r1, up to ±0.01--0.02 pix in the corners in r).
A larger difference, or an offset, suggests the trace correction wasn't applied.

**Detector correction** (:numref:`figDetectorCorrections`;
``scripts/plotDetectorCorrections.py`` and ``scripts/correlateDetectorCorrections.py``).
The correction should look like a property of the detector:

* rms of 0.013--0.021 pix (b, r, m) and 0.008--0.010 pix (n),
  with the largest values (up to about 0.2 pix) along the edges of the CCDs (the epoxy blobs);
* the r and m corrections of a spectrograph, which share their CCDs, correlated
  (0.7--0.9 near the CCD edges, about 0.4 in the interior),
  and b, on different CCDs, not.

The right-CCD transforms of r and m differ by up to 0.16 pix in x and 0.28 pix in y;
this is known, not a failed fit.

.. _figResidualsDx:

.. figure:: figures/detectorMapResiduals_dx.png
   :width: 100%

   Median x residual of the arc lines about the Run 30 detectorMaps,
   in 128 × 128 pix bins with at least 5 lines.
   Each arm has its own color scale.
   The bins are too large to show the narrow features at the edges of the CCDs.

.. _figResidualsDy:

.. figure:: figures/detectorMapResiduals_dy.png
   :width: 100%

   As for :numref:`figResidualsDx`, for y.
   The horizontal bands in b, m and n are errors in the reference wavelengths.

.. _figTraceResiduals:

.. figure:: figures/traceResiduals_r1.png
   :width: 100%

   Median x residual of the arc lines (left), the traces (center)
   and their difference (right) about the Run 30 r1 detectorMap,
   in 128 × 128 pix bins.
   The lower panels show the median over each column of bins.

.. _figDetectorCorrections:

.. figure:: figures/detectorCorrections.png
   :width: 100%

   The detector correction (x) of each Run 30 camera, in pix, with its rms over the detector.


.. _checksPsfMatch:

psfMatchCalibs
--------------

**Automatic checks.**
Each job checks its results.
Beyond the *fail* threshold the job raises an error (unless ``checks.doFail=False``);
beyond the *flag* threshold it logs "Results are flagged as suspect"
and lists the check in the ``PSFMATCH_FLAGS`` header of its outputs.
The value of every check is in the headers (``PSFMATCH_<CHECK>``),
along with the reference visit (``PSFMATCH_REF_VISIT``),
the calib detectorMaps used (``PSFMATCH_REF_CALIB_ID``, ``PSFMATCH_TARGET_CALIB_ID``),
the arm whose kernel was used (``PSFMATCH_KERNEL_ARM``)
and whether the target was warped (``PSFMATCH_WARP``).

.. list-table:: Checks of ``psfMatchCalibs`` (default thresholds).
   :header-rows: 1
   :widths: 30 40 15 15

   * - Check (header)
     - Quantity
     - Flag
     - Fail
   * - ``OFFSET_PEAK``
     - Correlation coefficient at the peak of the integer-offset search
     - < 0.1
     - < 0.05
   * - ``OFFSET_X``, ``OFFSET_Y``
     - Integer offset at the limit of the search (±3 pix in x, ±15 pix in y)
     - ---
     - at the limit
   * - ``KERNEL_SUM``
     - Kernel sum divided by the ratio of exposure times (target/reference)
     - outside 0.3--3
     - outside 0.2--5
   * - ``KERNEL_DX``, ``KERNEL_DY``
     - Median shift of the kernel (after the warp), pix
     - > 2.5
     - > 3.5
   * - ``GRID_FRACTION``
     - Fraction of grid points with a measured peak shift
     - < 0.75
     - < 0.25
   * - ``CHECK_XRMS``, ``CHECK_YRMS``
     - Robust rms of the new detectorMap about the predicted peak shifts, pix
     - > 0.08
     - > 0.15
   * - ``TARGET_LINE_DX``, ``TARGET_LINE_DY``, ``TARGET_TRACE_DX``
     - Median residual of the target's lines and traces about the new detectorMap, pix
     - > 0.1
     - > 0.2

The thresholds are set to catch a failed job.
In Run 26, the kernel sum (which follows the sky brightness as well as the exposure time)
had 5th and 95th percentiles of 0.37--0.51 and 1.7--2.2;
it isn't measured for b.

**By eye,** from the log of each job:

* "New detectorMap reproduces peak shifts to ..." gives the rms and its floor
  (the difference between the target's and the reference's calib detectorMaps,
  about 0.01--0.05 pix in Run 26).
  An excess over the floor of more than 0.02 pix (in quadrature) is worth investigating.
* "Target measurements about new detectorMap" gives the soften of the target's lines and traces.
  The checks test only the median offsets, not this scatter,
  so a PSF model broken over part of the detector can pass them.
  Compare with :numref:`figPsfMatchTarget`.
* The adjustment of the reference detectorMap (its "Final result" line, early in the log)
  should have a soften similar to the detectorMap fit.
* Every job should have outputs for all four spectrographs.

**Over the run,** with ``scripts/plotPsfMatchQa.py`` (from the ``psfMatchCalibs_log`` datasets):

* the kernel shift of each camera against epoch (:numref:`figPsfMatchShifts`):
  jumps should coincide with focus changes, and spectrographs that share an epoch boundary
  should agree on whether something changed;
* the target soften of each camera against epoch (:numref:`figPsfMatchTarget`):
  look for outliers.

.. _figPsfMatchShifts:

.. figure:: figures/psfMatchShifts.png
   :width: 100%

   Change in the line positions between the production Run 26 detectorMaps and each epoch,
   measured by ``psfMatchCalibs``.
   Points are the median over the detector (removed by the per-exposure adjustment),
   and error bars the rms over the detector (not removed).
   b uses the kernel of the primary red arm (m where an epoch has no r target),
   so its shifts are those of that arm.

.. _figPsfMatchTarget:

.. figure:: figures/psfMatchTarget.png
   :width: 100%

   Soften of the lines (x and y) and traces (x) of each Run 26 target
   about its new detectorMap, for each camera and epoch, with the median (bar).


Reductions
----------

These test the propagated calibrations end to end.
:doc:`run26` describes how each was measured and gives the Run 26 values.

**Per-exposure offsets.**
For each camera-visit, evaluate the adjusted detectorMap (``detectorMap`` from ``reduceExposure``)
minus the calib detectorMap at the middle fiber and wavelength,
and plot it against visit, colored by epoch.
The offsets should be small and show no jumps within an epoch;
a jump means a focus change the epochs missed, or an exposure given the wrong epoch's calibrations.

.. list-table:: End-to-end tests, and the Run 26 values (median over camera-visits).
   :header-rows: 1
   :widths: 25 45 30

   * - Test
     - What it tests
     - Run 26
   * - Per-exposure offsets
     - Epoch boundaries and calib assignment
     - No jumps within an epoch
   * - Sky lines
     - detectorMap, x and y
     - x soften at most 0.032 pix; y soften 0--0.022 pix (r), 0.034--0.074 pix (b, m, n)
   * - Static structure
     - Sources of the residual
     - y rms 0.025--0.085 pix, mostly line list and slit offsets
   * - Quartz traces
     - detectorMap, x
     - x soften 0--0.04 pix
   * - Quartz flux
     - fiberProfiles
     - stable to 0.16--0.8%
   * - Twilight
     - Wavelength scale, independent of lamps and sky lines
     - -2.1 to +0.9 km/s about the certified maps (about the adjusted maps, r is offset; PIPE2D-2080)
   * - Arcs
     - detectorMap, independent of the sky
     - 0.03 pix in y in b and r; 0.08 pix in n
