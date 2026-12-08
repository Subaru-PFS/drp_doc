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
   and added an empirical correction for distortions in the detector itself,
   which reduces the systematic error in x to zero, or nearly zero, for the optical cameras.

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

We demonstrate the system on the reprocessing of Run 26 (January 2026),
using calibrations made in Run 30 (September 2026),
in :doc:`run26`.

.. _PIPE2D-1823: https://pfs-jira.naoj.org/jira/browse/PIPE2D-1823


Conventions
-----------

* Positions and residuals are in pixels (pix).
  Wavelengths are in nm.
  Where it helps, spectral (y) quantities are also given as velocities,
  using the approximate scales at the center of each arm:
  b 42.9 km/s per pix, r 31.6 km/s per pix,
  m about 16 km/s per pix, and n about 21 km/s per pix.

.. PP: Why "about" for m and n but not b and r?

* x is the spatial dimension (across the fibers) and y is the spectral dimension.
* We report fit quality mostly as a "soften" value:
  the systematic error that,
  added in quadrature to the measurement errors,
  gives :math:`\chi^2/\mathrm{dof} = 1`
  (``pfs.drp.stella.utils.math.calculateSoftening``).
  Unlike an rms, it excludes the measurement noise,
  so it measures the systematic error of the model.
  A soften of zero means the scatter is fully explained by the measurement errors
  (which may themselves be overestimated),
  so small soften values should be read as upper limits on the systematic error.
* Cameras are named by arm and spectrograph module (SM),
  e.g., ``r1`` is the red arm of SM1.
* The code is in ``drp_stella``;
  module names below are relative to ``pfs.drp.stella``.
