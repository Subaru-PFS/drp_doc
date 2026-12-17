Focus changes
=============

The problem
-----------

Each spectrograph module has a single hexapod,
which moves the slit, and so focuses all the arms of the module together.
The hexapod is moved during some calibration sequences
(e.g., the fiberProfiles sequences)
and occasionally at other times.
Before Run 29, a bug in how we were using the hexapod meant that
it didn't return to (near) its original position after a move,
so the focus changed.
This was fixed before Run 29:
the hexapod now returns to its original position after moves,
and the focus is much more stable.
It isn't perfectly stable:
measuring the focus on every exposure (PIPE2D-2064) shows three changes of 0.012--0.019 mm
within single nights in Runs 29 and 30.
The header keyword ``W_SHEXDT`` records the MJD of the last hexapod move:
two exposures with the same value were taken without a move in between.
Different values don't prove that the focus differs,
since the hexapod may have been returned to the same position;
and the same value doesn't guarantee the same focus:
PIPE2D-2064 found two changes without a hexapod move
(SM1 on 8 January in Run 26, and SM1 on 18 July in Run 29).
So ``W_SHEXDT`` is a guide, not a substitute for measuring the focus.

A small change in focus has two effects on the data:

1. **The positions change.**
   The lines and traces move,
   by an amount that varies across the detector.
   A constant shift is absorbed by the per-exposure adjustment of the detectorMap
   (``AdjustDetectorMapTask``),
   but the variation across the detector is not.
2. **The PSF changes.**
   This has two consequences:

   * The fiberProfiles,
     which model the spatial profile of each fiber and are used to extract the spectra,
     no longer match the data.
   * The arc and sky lines are centroided with ``SdssCentroid``,
     which measures the position of the *peak* of the (smoothed) image,
     not its flux-weighted centroid.
     The difference between the two (the "peak-to-centroid bias")
     depends on the shape of the PSF, especially its asymmetry,
     so a change in the PSF changes the measured line positions
     even where the light hasn't moved.

In practice, the detectorMaps changed through a run,
stepwise rather than continuously,
as the fiberProfiles sequences at the beginning or end of a night moved the hexapod.
These changes, due to the focus moves, are not linear across the detector.
Run 26 (before the fix) was the worst example:
adjusting the detectorMap measured at the start of the run needed at least a second-order
polynomial to follow the changes in x.
We needed to understand why the system was changing non-linearly.
The PSF-matching kernels gave the answer:
the changes follow from the change in focus.
Most of the change in the line positions is a shift of the light
(0.32 pix rms over the detector in the example of :numref:`figBiasChange`);
the change in the PSF shape, through the peak-to-centroid bias, is a smaller part (0.04 pix rms).

We don't have a detectorMap and fiberProfiles for every focus state
(the focus changed about once per night),
so we need to measure the change in focus from the data and apply it to existing calibrations.

:numref:`figPsfMatchShifts` shows the size of the problem in Run 26.
The average positions for each epoch of the run
(relative to the production Run 26 detectorMaps)
change by up to 2 pix over the run.
More concerning is the variation over the detector within an epoch
(the error bars in :numref:`figPsfMatchShifts`):
it can be measured well in x, it is not linear,
and it reaches 0.4 pix rms late in the run for SM1, the worst of the modules.
An order-0 adjustment can't remove it,
and in the blue arm there aren't enough lines to fit it.


The solution
------------

We measure the change in the PSF between two exposures directly,
with a PSF-matching kernel,
and use it to update the detectorMap, fiberProfiles and imagePsf.
The kernel :math:`K` convolves the PSF of a *reference* exposure
to match the PSF of a *target* exposure:

.. math::

   P_\mathrm{target} = K \otimes P_\mathrm{reference}

* The **reference** exposure has the same focus as the calibrations
  (detectorMap, fiberProfiles and imaging PSF)
  that we want to propagate.
* The **target** exposure has the focus we want to propagate them to:
  an arc, or a sky exposure from the science data itself.

The reference and target exposures must have the same kind of emission lines
(the same arc lamps, or sky lines),
so that the kernel can be measured.

Given the kernel:

* The **centroids** of the lines and traces move by the first moment of the kernel
  (with a minus sign, because ``lsst.afw.math.convolve`` is a correlation).
* The **peaks** (what we measure) move by that plus the change in the peak-to-centroid bias:
  the bias of the reference PSF convolved with the kernel,
  minus the bias of the reference PSF.
  Calculating this needs a model of the 2D PSF at the reference focus.
* The **fiberProfiles** are convolved with the kernel (collapsed to one dimension)
  and moved to follow the new traces.
* The **imagePsf** is convolved with the kernel.

This needs four pieces, described in the following pages:

1. :doc:`fitImagePsf` (``FitImagePsfTask``):
   a model of the 2D PSF at the reference focus, from arc exposures.
2. :doc:`centroidBias` (``calculatePeakToCentroidBias``):
   the difference between the peak and centroid of a PSF,
   measured as the pipeline measures lines.
3. :doc:`psfMatch` (``PsfMatchTask``):
   the PSF-matching kernel between two spectrograph exposures.
4. :doc:`psfMatchCalibs` (``PsfMatchCalibsTask``):
   combines the above to produce a new detectorMap, fiberProfiles and imagePsf for the target.

.. _figPsfMatchShifts:

.. figure:: figures/psfMatchShifts.png
   :width: 100%

   Change in the positions of the lines (peaks) between the production Run 26
   detectorMaps and each epoch of Run 26,
   as measured by ``psfMatchCalibs``
   (the shift of the PSF-matching kernel after the warp, including the integer offset;
   see :doc:`psfMatchCalibs`).
   Points are the median over the detector and error bars are the rms over the detector
   (not an uncertainty):
   the median is removed by the per-exposure adjustment, but the rms is not.
   The b panels are not independent measurements:
   the b arm uses the kernel of the r arm, so its shifts are those of r by construction.
   The jump of about 2.3 pix in y for SM4 at e12, in every arm,
   coincides with a step of about 0.09 mm in the slit focus of SM4
   at the same epoch boundary (:numref:`figFocusRun26`);
   its cause beyond that hasn't been investigated.
