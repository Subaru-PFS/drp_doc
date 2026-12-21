Introduction
============

The detectorMap is the mapping between the spectrograph coordinates
(fiberId, wavelength) and the position (x, y) on the detector.
Every step of the 2D pipeline that touches the image relies on it:
the fiber traces used to extract spectra are placed by it,
and the wavelength calibration of every extracted spectrum comes from it.
A position error of 0.01 pix corresponds to about 0.4 km/s in the blue arm
and 0.3 km/s in the red arm,
so we want the detectorMap to be accurate to a few hundredths of a pixel
in both dimensions, over the whole detector, for every exposure.

This document describes the system we built (under `PIPE2D-1823`_) to achieve that,
and how to use it.
It has two parts:

1. **Fitting the detectorMap** (:doc:`model`, :doc:`quality`).
   The detectorMap model follows the light path from the slit to the pixels.
   We have improved how it is fitted to arc lines and quartz traces
   (including correcting the trace centroids to the frame of the line peaks),
   and added an empirical correction for distortions in the detector itself.

2. **Propagating calibrations through a change in focus**
   (:doc:`focus` and the pages that follow).
   The spectrograph modules are focused by moving the slit with a hexapod,
   and small changes in focus between when the calibrations were made
   and when the science data are taken change both the positions of the traces and lines
   and the shape of the PSF.
   The per-exposure adjustment of the detectorMap (a constant offset) cannot follow such a change.
   Rather than re-measuring the detectorMap and fiberProfiles at every focus,
   we measure the change in the PSF from the data,
   using a PSF-matching kernel,
   and use it to adjust the existing calibrations (``psfMatchCalibs``).

The hexapod was fixed before Run 29,
so the focus has been much more stable since,
and the propagation is needed mostly for reprocessing earlier runs (up to Run 28),
which is done by the pipeline team when a run is reprocessed.
The focus can still change
(PIPE2D-2064 finds single-night changes of 0.012--0.019 mm in Runs 29 and 30),
so the same tools can be used for later runs.

We demonstrate the system on the reprocessing of Run 26 (January 2026),
using calibrations made in Run 30 (September 2026),
in :doc:`run26`.
That demonstration was made with the code as it was in November 2026,
before the trace centroids were corrected to the frame of the line peaks
(the fits in :doc:`quality` are with the current code);
the open items are collected in :doc:`openItems`.

.. _PIPE2D-1823: https://pfs-jira.naoj.org/jira/browse/PIPE2D-1823


Conventions
-----------

* Positions and residuals are in pixels (pix).
  Wavelengths are in nm.
  Where it helps, spectral (y) quantities are also given as velocities,
  using the approximate scales at the center of each arm:
  b 39 km/s per pix, r 32 km/s per pix,
  m 18 km/s per pix and n 22 km/s per pix
  (from the dispersion at the center of the Run 30 detectorMaps).

* x is the spatial dimension (across the fibers) and y is the spectral dimension.
* We report fit quality mostly as a "soften" value:
  the systematic error that,
  added in quadrature to the measurement errors,
  gives :math:`\chi^2/\mathrm{dof} = 1`
  (``pfs.drp.stella.utils.math.calculateSoftening``).
  Unlike an rms, it excludes the measurement noise,
  so it measures the systematic error of the model,
  provided the measurement errors are right.
  They aren't:
  the centroid errors are larger than the scatter between repeated measurements
  (for arc lines, the scatter between exposures taken minutes apart is 0.76--0.78
  of the reported error in b and r, and 1.0 in n;
  for traces, :math:`\chi^2` per point in the fits is 0.5--0.7 in b and r);
  see PIPE2D-2056.
  With over-estimated errors, a systematic error smaller than the excess
  leaves the soften at zero,
  so soften values are *lower* limits on the systematic error,
  and a soften of zero means only that the errors are at least as large as the scatter.
  This affects x (dominated by the traces) much more than y
  (set by the brightest lines, whose errors are small).
  Where it matters, we also give the robust rms,
  which is an upper limit on the systematic error.
* Cameras are named by arm and spectrograph module (SM),
  e.g., ``r1`` is the red arm of SM1.
* The code is in ``drp_stella``;
  module names below are relative to ``pfs.drp.stella``.


Terms
-----

calib detectorMap
   The detectorMap certified for an exposure (``detectorMap_calib``),
   before the per-exposure adjustment.
epoch
   A period of constant focus, which gets one set of propagated calibrations
   (:doc:`psfMatchCalibs`).
imagePsf
   A model of the 2D PSF over the detector, fit to arcs (:doc:`fitImagePsf`).
peak-to-centroid bias
   The difference between the position measured by ``SdssCentroid`` (the peak)
   and the flux-weighted centroid of a line (:doc:`centroidBias`).
reference, target
   In the propagation, the exposure at the focus of the calibrations (the reference)
   and the exposure at the focus they are propagated to (the target).
   :doc:`psfMatch` calls the reference the *source*.
shaka arc
   A sparse arc, with only every fourth fiber lit,
   so that the lines of each fiber are isolated (:doc:`fitImagePsf`).
soften
   The systematic error that, added in quadrature to the measurement errors,
   gives :math:`\chi^2/\mathrm{dof} = 1` (see Conventions, above).
trace correction
   The correction of the quartz trace centroids to the frame of the line peaks
   (:ref:`traceCorrection`).
