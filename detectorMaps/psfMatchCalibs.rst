Propagating calibrations: psfMatchCalibs
========================================

In this chapter, the *reference* is what :doc:`psfMatch` calls the source
(the exposure at the focus of the calibrations; the kernel convolves it),
and the *target* is the same in both.

``PsfMatchCalibsTask`` (``psfMatchCalibs.py``) combines the pieces of the previous pages
to make a detectorMap, fiberProfiles and imagePsf for the focus of a target exposure,
from calibrations made at the focus of a reference exposure.
It runs in the ``psfMatchCalibs.yaml`` pipeline:

1. ``isr`` and ``cosmicray`` (which writes the ``calexp`` read by ``psfMatchCalibs``);
2. ``calibsForVisit``: copies the calibs valid for each of the two visits
   (``detectorMap_forVisit``, ``fiberProfiles_forVisit``, ``imagePsf_forVisit``),
   since the ``psfMatchCalibs`` quantum covers two visits and has no temporal dimension
   for looking up calibs;
3. ``psfMatchCalibs``.

The data query selects exactly two visits for a camera or set of cameras,
and ``-c parameters:referenceIsLater=True`` (or ``False``)
says whether the reference is the one with the larger visit number.
For the reference, the task uses the detectorMap, fiberProfiles and imagePsf;
for the target, only the detectorMap (for the warp).


Steps
-----

1. **Adjust the reference detectorMap** (``doAdjustReference``).
   The calibrations may have drifted between when they were made and the reference exposure,
   so we centroid lines and traces on the reference
   and adjust its detectorMap with ``AdjustDetectorMapTask``
   (traces are always used, ``doForceTraces``, even for arcs).
   The trace centroids are corrected to the frame of the line peaks
   with the reference imagePsf (:ref:`the trace correction <traceCorrection>`).
   The rest of the calculation is relative to this adjusted detectorMap.

2. **Warp** (``doWarp``, default).
   The shift between the reference and the target can be several pixels,
   and vary over the detector, more than a 9 × 9 kernel can represent.
   So the target is warped onto the reference frame
   using the target's calib detectorMap (not adjusted)
   and the adjusted reference detectorMap.
   The kernel then measures the change relative to the target's calib detectorMap;
   errors in that detectorMap cancel, since the warp is undone later.

3. **Measure the kernel** with ``PsfMatchTask`` (:doc:`psfMatch`),
   from the reference to the (warped) target.
   The pfsConfigs of both exposures are used for masking FLUXSTD fibers
   and finding breaks in the fiber comb.
   For sky targets, the line list is used for line-ratio scaling
   (``lineMode`` = ``auto`` uses the line list when the target has no lamps).
   ``psfMatchCalibs`` changes two ``PsfMatchTask`` defaults:

   * the spatial order of the kernel is 3 (rather than 1),
     since a linear kernel can't follow the curvature of the change in position with focus,
     especially at the edges of the detector;
   * spatial clipping of stamps is off:
     where few lines constrain the kernel (e.g., the ends of the n arm),
     clipping rejected all the stamps,
     leaving the kernel to extrapolate (with errors of up to about 1 pix for n4).

4. **Peak shifts.**
   On a grid of up to 40 fibers (evenly spaced in index) × 40 rows
   (with a 20 pix margin top and bottom),
   we calculate the shift of the peaks (``calculatePeakShifts``):
   the centroid shift (minus the first moment of the kernel)
   plus the change in the peak-to-centroid bias
   (:doc:`centroidBias`, using the reference ``imagePsf``
   and the configuration of the ``centroidLines`` subtask).
   With the warp, the shift of the warp itself
   (at fixed fiberId and wavelength, from the reference to the target detectorMap)
   is added.

5. **Fit a distortion.**
   A 2D polynomial of order 3 (``distortionOrder``) is fit to the peak shifts
   (in detector coordinates, i.e., before the chip-gap transform),
   with 3 iterations of 4-sigma rejection,
   and appended to the distortions of the optics model of the adjusted reference detectorMap
   (``addOpticsDistortion``).
   Because it's in the optics model,
   the per-exposure adjustment (which replaces the slit distortion) preserves it.
   As a check of the fit (not the data),
   the new detectorMap is compared with the predicted shifts
   ("New detectorMap reproduces peak shifts to ...").

6. **FiberProfiles.**
   For each swath of each fiber profile,
   the kernel is realized at the position of the fiber,
   summed over y to give a 1D kernel normalized to unit sum,
   and correlated with the (oversampled) profile.
   The profile is then shifted (by spline interpolation)
   to follow the trace from the adjusted reference detectorMap to the new detectorMap.
   With the warp, the shift of the trace due to the warp (at fixed row) is removed,
   since the kernel doesn't include it.
   The normalization is copied unchanged.

7. **imagePsf.**
   The PSF of the target is the reference imagePsf convolved with the kernel
   (``ConvolvedPsf``, in ``convolvedPsf.py``).
   The shift in the kernel is removed, so the PSF is centered on the requested position.
   This PSF is needed to correct the trace centroids of exposures at the target's focus
   (in the per-exposure adjustment), so it must be certified with the detectorMap.

8. **Check against the target** (``doCheckTarget``, default).
   Lines and traces are measured on the target with the new detectorMap and fiberProfiles
   (with the traces corrected using the new imagePsf),
   and their residuals reported about the median
   (the per-exposure adjustment will remove an overall offset).
   Lines are used only if unflagged, with status ``GOOD``, and with signal-to-noise ratio above
   ``targetMinSignalToNoise`` (20).
   The statistics include the soften values, computed as in ``fitDetectorMap``,
   after 3 iterations of 4-sigma rejection.
   Look for "Target measurements about new detectorMap" in the log.

The outputs are ``detectorMap_candidate``, ``fiberProfiles_candidate`` and ``imagePsf_candidate``,
which are certified with ``certifyDetectorMaps.py``, ``certifyFiberProfiles.py``
and ``certifyImagePsfs.py``,
and the kernel, ``psfMatchKernel`` (for the target visit).


The blue arm
------------

The b arm has too few sky lines to measure a good kernel.
Instead, it uses the kernel measured for the red arm (``kernelArm=r``; or ``m``)
of the same spectrograph, with the same reference and target visits.
The kernel is evaluated at the same pixel position:
the same fiber is only a few tens of pixels away in the other arm,
and the kernel varies slowly.
Each spectrograph module has a single hexapod, which moves the slit,
so a change in focus is common to all the arms of the module;
this is why we expect the red-arm kernel to describe the blue arm.
It assumes that the change since the target's calib detectorMap
(focus and position) is the same in both arms,
and that the calib detectorMaps are equally good in both arms.
The kernel must have been measured with the same ``doWarp`` setting
(and against the same reference visit);
the code doesn't check this,
but the provenance headers (``PSFMATCH_KERNEL_ARM``, ``PSFMATCH_WARP``, ``PSFMATCH_REF_VISIT``)
record what was used.

The b sky lines are all redward of 557 nm (:numref:`figRun26Components`),
so the sky can't test the assumption over the blue end of the b detector.
Lamps can: on the Ne, Kr and HgCd arcs of 27 January (139728--139742),
reduced with the propagated calibrations of the last epoch,
the 16--17 b lines blue of 557 nm have a y soften of 0.023--0.037 pix
(0.9--1.5 km/s).

In practice, run the red arm first,
then the blue arm with the red arm's output collection added to the inputs::

    pipetask ... -i <red output>,<calibs>,... -o <blue output> \
        -d "visit IN (TARGET, REFERENCE) AND arm = 'b'" \
        -c parameters:referenceIsLater=True -c psfMatchCalibs:kernelArm=r

The other arm's kernel is found by a prerequisite lookup (``lookupDatasetsForArm``),
which must find exactly one ``psfMatchKernel`` for the target visit.
No ``psfMatchKernel`` is written for the blue arm;
its imagePsf is the b reference imagePsf convolved with the red-arm kernel.


Choosing inputs
---------------

**Reference.**
The reference must have the same focus as the calibrations being propagated.
For Run 26 we used one sky exposure from Run 30 for each kind of red arm.
For r (and b, n), 148258 is an "all sky" exposure (900 s),
with fibers placed on blank sky,
which maximizes the number of uncontaminated fibers.
There are no all-sky exposures with the m arm,
so for m we used a science exposure (150780, 450 s).

**Target.**
The calibrations apply to all exposures taken at the same focus as the target,
so the target should be chosen to represent a period with constant focus (an "epoch"):

* Epochs should be chosen on the basis of identified changes of focus through the run
  (e.g., from a measurement of the focus for each visit).
  When no other information exists,
  the time of the last hexapod move (``W_SHEXDT`` in the raw headers) is a helpful guide.
  For Run 26, epochs were bounded by hexapod moves
  (moves within an hour of each other in different spectrographs counting as one)
  and by local noon;
  measurements of the focus for each visit (:numref:`figFocusRun26`) show that this was overkill,
  as some neighboring epochs have no change in focus.
  Read from the focus measurements (PIPE2D-2064),
  Run 26 has 11, 5, 4 and 6 epochs in SM1--SM4, against the 24 we used;
  one set of calibrations across the long SM2 and SM3 epoch (10--19 January)
  did as well as the nightly sets.
* Each epoch gets one target for r and one for m, where it has sky exposures in that arm.
  Candidates are sky exposures (science type, no lamps) with exposure time of at least 100 s,
  excluding engineering exposures (e.g., focus sweeps and raster scans)
  and exposures on the fibers-at-home design.
  We prefer, in order:
  visits already validated by hand;
  the most spectrographs;
  the program (SSP_CO, SSP_GE, others, then SSP_GA);
  and the longest exposure time.
* An epoch without a suitable sky exposure borrows the calibrations of the nearest epoch in time
  that has one.
  Assigning to the nearest neighbor keeps each set of calibrations' validity contiguous
  and prevents overlapping validity ranges.
  (The Run 26 r certifications have six gaps between validity ranges;
  none contains a red-arm exposure, so they are harmless.)

:numref:`figFocusRun26` shows the slit focus of each spectrograph through Run 26,
measured for every exposure from the change in the spatial scale (magnification) of the spectrum,
calibrated with a through-focus sequence of Ne arcs from Run 31.
The focus is constant between hexapod moves (scatter of at most 0.0013 mm within an epoch),
and changes in steps.
But not every move changed the focus:
e04--e11 have the same focus to within about 0.003 mm in all four spectrographs,
as do e13--e14, e16--e17, e18--e20 and e22--e23,
so about half of the 24 epochs could have been merged with their neighbors.

.. _figFocusRun26:

.. figure:: figures/focusRun26.png
   :width: 85%

   Slit focus offset against time for each spectrograph in Run 26,
   measured on every exposure as in PIPE2D-2064,
   from the b (blue) and r (orange) arms,
   relative to the nominal focus of the Run 31 through-focus calibration.
   Each point is one exposure: dots are sky lines, open squares are quartz traces,
   and stars are Ne arcs.
   The grey vertical lines are the boundaries of the epochs used for Run 26
   (hexapod moves and local noon), with the epoch numbers along the top.
   The constant b--r offset in each spectrograph is an uncertainty in the absolute zero point of each camera;
   the changes in focus agree between the arms to about 0.005 mm.

Arcs with lines covering the whole detector would be preferred as targets
(high signal-to-noise ratio, little continuum contamination, and little variability),
but arcs weren't taken regularly in earlier runs.
Run 26 has a few:
Ar, Xe, Ne, Kr and HgCd arcs on 8--9 January (136543--136557, 136783--136794),
and Ne, Kr and HgCd arcs with quartz on 27 January (139728--139742).
Two arc sets don't cover 24 epochs, so we used sky exposures.
The reference must then also be a sky exposure,
since the two must have the same kind of emission lines.

Where an arc is available, it makes a good target if its lamp has enough lines in the arm.
For the start of Run 26, Ne 136549 propagated from the Run 30 Ne 148324
predicts the lines of the other lamps to 0.003 pix in x and 0.02--0.03 pix in y in b and r,
before any per-exposure adjustment.
In n, Ne has too few lines:
the same pair gives a y soften of 0.078 pix on the Ar, Xe and Kr arcs,
worse than a sky target (0.058 pix), even though every check passes.
So Ne serves for b and r (and b through the r kernel), but not for n,
which needs a lamp with more lines there, or the sky.

**Arms.**
r and m each measure their own kernel.
n also measures its own kernel, from the OH lines,
against the reference of the epoch's primary red arm (r if present, otherwise m).
b uses the kernel of the epoch's primary red arm.

**Validity.**
The calibrations for each epoch are certified for the validity range of the epoch
(or the range of all the epochs that borrow them),
with ``certifyDetectorMaps.py``, ``certifyFiberProfiles.py`` and ``certifyImagePsfs.py``.
All three must be certified:
without the imagePsf, the per-exposure adjustment uses uncorrected traces
(with only a warning in the log).


.. _psfMatchCalibsChecks:

Checking the results
--------------------

The results are checked by the code (``psfMatchCalibs:checks``).
Each check has two thresholds:
beyond the *fail* threshold the task raises an error (unless ``checks.doFail=False``),
and beyond the stricter *flag* threshold the result is flagged:
a warning in the log ("Results are flagged as suspect")
and the name of the check in the ``PSFMATCH_FLAGS`` header of the outputs.
The value of every check is recorded in the headers (``PSFMATCH_<CHECK>``),
along with the provenance of the inputs:
the reference visit (``PSFMATCH_REF_VISIT``),
the ``CALIB_ID`` of the reference and target calib detectorMaps
(``PSFMATCH_REF_CALIB_ID``, ``PSFMATCH_TARGET_CALIB_ID``, ``PSFMATCH_TARGET_CALIB_INPUT``),
the arm whose kernel was used (``PSFMATCH_KERNEL_ARM``)
and whether the target was warped (``PSFMATCH_WARP``).

.. list-table:: Checks of ``psfMatchCalibs`` results (default thresholds).
   :header-rows: 1

   * - Check (header)
     - Quantity
     - Flag
     - Fail
   * - ``OFFSET_PEAK``
     - Correlation coefficient at the peak of the integer-offset search
     - < 0.1
     - < 0.05
   * - ``OFFSET_X``, ``OFFSET_Y``
     - Integer offset at the limit of the search
     - ---
     - at the limit
   * - ``KERNEL_SUM``
     - Kernel sum divided by the ratio of exposure times (target/reference)
     - outside 0.3--3
     - outside 0.2--5
   * - ``KERNEL_DX``, ``KERNEL_DY``
     - Median shift of the kernel alone (excluding the warp), pix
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
     - Median residual of the target lines and traces about the new detectorMap, pix
     - > 0.1
     - > 0.2

Notes on reading them:

* **Kernel sum.** The sky brightness changes between exposures,
  so the kernel sum varies more than the exposure times suggest:
  over the 164 kernels measured for Run 26,
  the 5th and 95th percentiles were 0.37--0.51 and 1.7--2.2 (depending on the arm).
  The thresholds are set to catch a failed fit, not a change in the sky.
  The kernel sum isn't measured for b (which uses the red-arm kernel).
* **Kernel shift.** The shift of the kernel (after the warp, including any integer offset)
  is the change since the target's calib detectorMap was made.
  A shift approaching the half-width of the kernel (4 pix) is suspect.
* **Reproduction.** With the warp, this has a floor:
  the residual of the warp shift (target calib minus reference detectorMap)
  about an order-3 polynomial, which is mostly structure along the traces
  that differs between the two calib detectorMaps.
  An excess over the floor of more than 0.02 pix (in quadrature) is worth investigating;
  the floor itself is in the log
  ("New detectorMap reproduces peak shifts to ...").
* **Target check.** The soften values of the lines and traces on the target
  are in the log ("Target measurements about new detectorMap"), but aren't checked.
* All four spectrographs should have outputs.


.. _psfMatchCalibsSharpness:

The reference as the source
---------------------------

``PsfMatchTask`` convolves the source,
so it assumes the source has the sharper PSF (:doc:`psfMatch`),
but ``psfMatchCalibs`` always uses the reference as the source,
whatever the focus of the target.
When the target is the sharper,
the kernel can't fully represent the change in the PSF,
but that matters less than it might seem:

* the positions come mainly from the shift of the kernel (its first moment),
  which a kernel can represent whichever image is sharper;
  the change in the PSF shape enters only through the change in the
  peak-to-centroid bias, which is small (:doc:`centroidBias`);
* the propagated imagePsf (the reference PSF convolved with the kernel)
  is then too broad, which affects the trace correction (:ref:`traceCorrection`);
* the check against the target (step 8) measures the result directly,
  whichever image is the sharper.

We didn't select the Run 30 references for having the sharpest PSF,
and haven't measured which of the Run 26 targets is sharper than its reference;
we rely on the target check.
