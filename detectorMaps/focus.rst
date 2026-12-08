Focus changes
=============

The problem
-----------

Each spectrograph module has a single hexapod,
which moves the slit, and so focuses all the arms of the module together.
The hexapod is moved during some calibration sequences
(e.g., the fiberProfiles sequences)
and occasionally at other times,
and since the hexapod was fixed (before Run 29)
its moves and returns to nominal have been repeatable,
but not perfectly so.
The header keyword ``W_SHEXDT`` records the MJD of the last hexapod move:
two exposures with the same value were taken without a move in between.
(Different values don't prove that the focus differs,
since the hexapod may have been returned to the same position.)

.. PP: Point out that before Run 29, there was a bug in how we were using the hexapod, which resulted in it not returning to (near) its original position after moves were done, resulting in a change in focus position. Following Run 29, this was fixed and the hexapod now returns to its original position after moves, and the focus is stable.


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

In practice, the detectorMaps changed non-linearly through a run,
and Run 26 was the worst example.
Adjusting the detectorMap measured at the start of the run needed at least a second-order
polynomial to follow the changes in x,
and at the blue end of the b arm there are no lines near 400 nm to constrain the changes in y,
so we couldn't get good wavelength solutions there.
We needed to understand why the system was changing non-linearly.
The PSF-matching kernels gave the answer:
the changes follow from the change in the PSF,
which can be measured from the data in the red arm (where there are plenty of lines)
and applied to the blue arm,
greatly reducing the number of free parameters needed to describe the changes.

.. PP: The detectorMaps changed stepwise, not continuously, through a run (as fiberProfile sequences were run at the beginning or end of a night). These changes, due to focus moves, are not linear across the detector.
.. PP: Drop the bit about the blue arm: it's not relevant here.

The detectorMap and fiberProfiles are expensive to measure
(they need dedicated sequences of arc and quartz exposures,
and the fiberProfiles sequences themselves move the hexapod),
so we can't make them for every focus state.
Instead, we want to measure the change in focus from the data and apply it to existing calibrations.

.. PP: Just state that we don't have detectorMap and fiberProfiles for every focus state (since they changed about once per night), so we need to measure the change in focus from the data and apply it to existing calibrations.

:numref:`figPsfMatchShifts` shows the size of the problem in Run 26.
The average positions for each epoch of the run
(relative to the production Run 26 detectorMaps)
change by up to 2 pix over the run.
More concerning is the variation over the detector within an epoch
(the error bars in :numref:`figPsfMatchShifts`):
it can be measured well in x, it is not linear,
and it reaches 0.4 pix rms late in the run for SM1, the worst of the modules.
:numref:`figBiasChange` (in :doc:`centroidBias`) shows this variation for r1 in the last epoch.
An order-0 adjustment can't remove it,
and in the blue arm there aren't enough lines to fit it.

.. PP: Why are we citing a figure in a much later section?


The solution
------------

We measure the change in the PSF between two exposures directly,
with a PSF-matching kernel,
and use it to update the detectorMap and fiberProfiles.
The kernel :math:`K` convolves the PSF of a *reference* exposure
to match the PSF of a *target* exposure:

.. math::

   P_\mathrm{target} = K \otimes P_\mathrm{reference}

* The **reference** exposure has the same focus as the calibrations
  (detectorMap, fiberProfiles and imaging PSF)
  that we want to propagate.
* The **target** exposure has the focus we want to propagate them to:
  an arc, or a sky exposure from the science data itself.

.. PP: Note that both the reference and target exposures must have the same kind of emission lines (same arc lamps, or sky lines) so that the PSF-matching kernel can be measured.

Given the kernel:

* The **centroids** of the lines and traces move by the first moment of the kernel
  (with a minus sign, because ``lsst.afw.math.convolve`` is a correlation).
* The **peaks** (what we measure) move by that plus the change in the peak-to-centroid bias:
  the bias of the reference PSF convolved with the kernel,
  minus the bias of the reference PSF.
  Calculating this needs a model of the 2D PSF at the reference focus.
* The **fiberProfiles** are convolved with the kernel (collapsed to one dimension)
  and moved to follow the new traces.

This needs four pieces, described in the following pages:

1. :doc:`fitImagePsf` (``FitImagePsfTask``):
   a model of the 2D PSF at the reference focus, from arc exposures.
2. :doc:`centroidBias` (``calculatePeakToCentroidBias``):
   the difference between the peak and centroid of a PSF,
   measured as the pipeline measures lines.
3. :doc:`psfMatch` (``PsfMatchTask``):
   the PSF-matching kernel between two spectrograph exposures.
4. :doc:`psfMatchCalibs` (``PsfMatchCalibsTask``):
   combines the above to produce a new detectorMap and fiberProfiles for the target.

.. PP: psfMatchCalibs now also produces a new PSF for the target.

.. _figPsfMatchShifts:

.. figure:: figures/psfMatchShifts.png
   :width: 100%

   Change in the positions of the lines (peaks) between the production Run 26
   detectorMaps and each epoch of Run 26,
   as measured by ``psfMatchCalibs``
   (the shift of the PSF-matching kernel after the warp; see :doc:`psfMatchCalibs`).
   Points are the median over the detector and error bars are the rms over the detector
   (not an uncertainty):
   the median is removed by the per-exposure adjustment, but the rms is not.
   The b arm uses the kernel of the r arm, so its shifts are the same as for r.
   The jump of about 2.3 pix in y for SM4 at e12, in every arm,
   has not been investigated;
   it may be an instrumental adjustment, or a change in the production detectorMaps.
