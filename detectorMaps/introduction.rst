Introduction
============

The audience of this document is someone who desires to build the calibrations used to reduce PFS data,
and is familiar with ``pipetask``, butler collections, the certify scripts and validity ranges.

.. warning::

   **Every reduction now needs a certified imagePsf.**
   ``reduceExposure`` (and every other task that measures traces) corrects the trace positions
   using the imagePsf of the exposure, and fails if none is certified for it.
   This applies to all runs, not only those reprocessed as described here.
   Where no imagePsf is available, disable the correction, e.g.::

       -c reduceExposure:centroidTraces.doCorrectPsf=False

   The traces are then offset from the arc lines by up to a few hundredths of a pixel
   (see :ref:`traceCorrection`).

Up to and including Run 28, the focus of the spectrograph modules changed during each run:
moving the slit hexapod (e.g., for a fiberProfiles sequence) didn't return it to its original position.
A change in focus moves the traces and lines by up to a few tenths of a pixel,
in a pattern over the detector that the per-exposure adjustment of the detectorMap
(a constant offset) can't follow,
and changes the PSF, so the fiberProfiles no longer match the data.
The calibrations made at the start of such a run therefore don't match the rest of the run.

This document describes how to reprocess such a run:
build calibrations in a later run whose focus is stable (the *reference run*),
then propagate them to each period of constant focus (*epoch*) of the run being reprocessed.
The propagation measures the change in the PSF between an exposure at the reference focus
and an exposure in the epoch,
and uses it to make a detectorMap, fiberProfiles and imagePsf for the epoch
(:doc:`howItWorks`).
From Run 29 on, the focus is stable, and the data may be reduced without propagation.

The steps are:

1. **Build the reference calibrations** (:doc:`building`):
   the imagePsf, then the detectorMap, then the fiberProfiles.
2. **Identify the epochs** of the run being reprocessed,
   and choose a target exposure for each (:doc:`propagating`).
3. **Propagate** the reference calibrations to each epoch with ``psfMatchCalibs``,
   check the results, and certify them for the epoch.
4. **Check the calibration lookup** with ``checkCalibLookup.py``, and reduce the science exposures.
5. **Evaluate** the reductions with the tests of :doc:`checks`,
   comparing with the values found for Run 26 (:doc:`run26`).

Run 30 is the reference run used throughout,
and Run 26 is the run reprocessed as the demonstration.
The reference run must have the sparse arcs needed to fit the imagePsf,
which Run 30 is the first to have.


.. _traceCorrection:

The trace correction
--------------------

The detectorMap is defined by the peaks of the arc lines.
Traces of continuum sources are measured row by row,
which sums the PSF over y,
so their peaks differ from the line peaks by up to a few hundredths of a pixel,
in a pattern over the detector that follows the PSF.
Every task that measures traces therefore corrects them to the frame of the line peaks,
using the imagePsf of the exposure:
the detectorMap fit, ``reduceExposure``, ``measureFiberProfiles`` and ``fiberNorms``.
An imagePsf must be certified for every exposure these tasks process;
without one, the task fails.
(``psfMatchCalibs`` needs one only for the reference.)
The correction is disabled with ``-c <task>:centroidTraces.doCorrectPsf=False``,
as in the warning above.


Conventions
-----------

* Positions are in pixels (pix), and wavelengths in nm.
  x is the spatial dimension (across the fibers), and y the spectral dimension.
* Cameras are named by arm and spectrograph module (SM): ``r1`` is the red arm of SM1.
* Spectral (y) errors are also given as velocities,
  using the dispersion at the center of each arm:
  b 39, r 32, m 18 and n 22 km/s per pix.
* Fit quality is reported mostly as a **soften** value:
  the systematic error that, added in quadrature to the measurement errors,
  gives :math:`\chi^2/\mathrm{dof} = 1`.
  The measurement errors of lines and traces are over-estimated (PIPE2D-2056),
  so the soften is a *lower* limit on the true systematic error,
  and a soften of zero means only that the errors are at least as large as the scatter.
  This affects x (dominated by traces) much more than y.
  The robust rms, which includes the measurement noise, is an upper limit.


Terms
-----

calib detectorMap
   The detectorMap certified for calibration (``detectorMap_calib``),
   before the per-exposure adjustment.
epoch
   A period of constant focus in the run being reprocessed,
   which gets one set of propagated calibrations.
imagePsf
   A model of the 2D PSF over the detector, fit to arc lines.
reference run, reference exposure
   The run whose calibrations are propagated,
   and an exposure from it at the focus of those calibrations.
shaka arc
   A sparse arc, with only every fourth fiber lit,
   so that each line is isolated from those of the neighboring fibers.
target
   An exposure in an epoch, at the focus the calibrations are propagated to.
trace correction
   The correction of the trace centroids to the frame of the line peaks, described above.
