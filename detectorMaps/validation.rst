Validation and QA
=================

This page lists what we checked at each stage of the revised pipeline
to be sure that its products were good.
These are the checks to make when running the pipeline,
and the measurements that could be incorporated into the QA package.
Results are on the pages for each stage
and, for the Run 26 reprocessing, in :doc:`run26`.


Inputs
------

Before running anything, we checked the selection of exposures:

* **Epochs.** The epochs (:doc:`psfMatchCalibs`) follow the identified changes of focus in the run.
  Where they are based on hexapod moves instead,
  every selected exposure has ``W_SHEXDT`` in its raw header,
  and the epochs agree with what we know of the hexapod moves in the run.
* **Selection.** The quartz and twilight exposures selected are those expected,
  and no open-use science exposure was dropped as engineering.


detectorMaps
------------

**Fit statistics** (:numref:`tableDetectorMapFits`).
For every camera:

* the fit converged, and all 16 cameras have a detectorMap;
* xSoften and ySoften are comparable to earlier fits of the same data
  (e.g., ySoften of about 0.02 pix for b1 and r1, and xSoften of about zero);
* the number of lines of each species is sensible
  (n was fit for the first time, so this was most important there).

**Reserved lines.**
10% of the lines are reserved from the fit.
The robust rms of the residuals of the reserved lines should be the same as that of all the lines
(we found agreement to within 0.002 pix), showing that the fit is not overfitting.

**Residual maps** (:numref:`figResidualsDx`, :numref:`figResidualsDy`).
For each camera, we take the arc lines (not traces) used in or reserved from the fit,
from ``detectorMapLines``,
and map the median of their x and y residuals about the fitted detectorMap
in 128 × 128 pix bins (with at least 5 lines),
without removing an overall offset.
The maps show where the model is missing freedom.
For cameras with a poor y fit,
the per-line residuals separate three causes:

* errors in the reference wavelengths:
  per-line offsets that are the same in all four spectrographs
  (compare the rms between lines with the rms within lines);
* effects of brightness (saturation, non-linearity, persistence):
  a trend of the residual with flux;
* missing model freedom: structure in the maps.

For n, the reference wavelengths dominate.

**Lines against traces** (:numref:`figTraceResiduals`).
The x residuals of the arc lines (at their fiberId and wavelength)
and of the traces (at their fiberId and row)
are binned in the same way, along with their difference (lines minus traces).
The traces should be flat,
and the difference should be small (an rms of about 0.008 pix over the bins for r1).
A large-scale difference (up to about 0.03 pix before the correction)
is an offset between lines and traces that comes from the way the two are centroided,
not from the model (:ref:`the offset between lines and traces <lineTraceOffset>`).
This led to the correction of the trace centroids using the imagePsf
(:ref:`the trace correction <traceCorrection>`).
When the correction is applied, the log reports its median, rms and range
("Corrected trace centroids to the line frame using the PSF"),
and how many grid points were replaced where the PSF model is unreliable;
check that it was applied for every camera.

**Detector corrections** (:numref:`figDetectorCorrections`).
We map the x component of the detector correction (``BSplineDistortion``) for each camera,
with its rms over the detector.
The detector correction should describe the detector, not the optics or the slit,
so we checked that it behaves like a property of the detector:

* its largest features are at the edges of the CCDs (the epoxy blobs);
* the r and m corrections of the same spectrograph,
  which are measured independently on the same detector,
  are correlated (:numref:`tableCorrectionCorrelation`),
  over the whole detector, within 150 pix of the edges of the CCDs in x, and in the interior;
* the b corrections, measured on different detectors, are not correlated with r or m.

**Right CCD.**
Similarly, the right-CCD affine transforms of the r and m arms of the same spectrograph
should agree, since they share their CCDs.
Over the right CCD, they differ by at most 0.16 pix in x and 0.28 pix in y
(:doc:`model`).


imagePsf
--------

**Fit statistics.**
For every camera:

* the PSF size (the determinant radius at the average position)
  is about 1.2--1.26 pix, and consistent between the spectrographs of each arm;
* the number of candidates is reasonable
  (in the 8 December fits, 860--997 selected and 436--792 used per camera),
  including the dense candidates from HgCd in b and Ar in n;
* the number of candidates rejected as outliers is small
  (3--140 per camera in the same fits, most in b);
* saturated lines are not used as candidates
  (e.g., Ar 1047.3 nm in n is very bright).

**QA products** (``FitImagePsfQaTask``; see :doc:`fitImagePsf`):

* the :math:`\chi^2` of the candidates,
  for the candidates used in the fit and those reserved from it,
  and as a function of radius and flux;
* the stacked residual of the candidates after subtracting the model;
* maps of the FWHM and ellipticity over the detector,
  which should be smooth;
* each input exposure with the candidates subtracted,
  to look for structure that the model doesn't describe.


Peak-to-centroid bias
---------------------

The bias can be measured directly on the arc lines of a sparse ("shaka") arc,
as the ``SdssCentroid`` position minus the flux-weighted first moment of each line,
as the median in bins over the detector (:numref:`figCentroidBiasData`).
It should have a size and pattern over the detector comparable to that calculated from the imagePsf.

The change in the bias for a psfMatch job can be mapped over the detector
from the kernel and the reference imagePsf,
along with the centroid shift and the peak shift (:numref:`figBiasChange`),
using ``calculatePeakShifts`` as ``psfMatchCalibs`` does.


psfMatch
--------

**Each job** (:ref:`the checks in psfMatchCalibs <psfMatchCalibsChecks>`).
The code applies the checks:
a job beyond a failure threshold fails,
and one beyond a flag threshold is listed in the ``PSFMATCH_FLAGS`` header of its outputs
(with a warning in the log).
Look for any flags, and check by eye what the code doesn't:

* the new detectorMap reproduces the predicted peak shifts
  to within the floor set by the difference between the target and reference calib detectorMaps
  (an excess of more than 0.02 pix in quadrature is worth investigating);
* the lines and traces measured on the target about the new detectorMap
  have a small soften
  (:numref:`figPsfMatchTarget`);
* the soften of the adjustment of the reference detectorMap
  is similar to that of the detectorMap fit;
* every job has outputs for all four spectrographs.

**Over the run.**
From the ``psfMatchCalibs_log`` of every job,
we plotted the kernel shift (the median and the rms over the detector)
against epoch for each camera (:numref:`figPsfMatchShifts`),
looking for jumps that don't correspond to hexapod moves,
and for disagreement between spectrographs;
and the soften of the target check for each camera and epoch (:numref:`figPsfMatchTarget`).
Jobs that failed these checks are listed in :doc:`run26`;
not all of them have been investigated.


Certification and calib lookup
------------------------------

A camera without a calib certified in our collection
quietly falls back to the production calibs.
So before reducing, we checked that
the ``detectorMap_calib``, ``fiberProfiles`` and ``imagePsf``
found for every (visit, camera) to be reduced
come from the psfMatch job planned for that visit's epoch.
This check must be clean before reducing.


Reductions
----------

**Completeness.**
Every planned (visit, camera) was reduced.

**Per-exposure adjustment.**
The constant offset of the per-exposure adjustment of each exposure,
plotted against visit and colored by epoch,
should be small and show no jumps within an epoch;
a jump suggests a hexapod move that the epochs missed,
or an exposure that got the calibs of the wrong epoch.

**End-to-end checks** (:doc:`run26`):

* **Sky lines:** the soften of the sky lines about the adjusted per-exposure detectorMaps,
  for every camera and visit,
  and the static structure (the mean residual over visits),
  decomposed into per-line and per-fiber parts to identify its source.
* **Quartz traces:** the soften of the traces about the adjusted per-exposure detectorMaps,
  and their static structure.
* **Quartz flux:** the stability of the extracted quartz flux over the run,
  which tests the propagated fiberProfiles.
* **Twilight:** solar absorption features, centroided against a solar template,
  measure the wavelength scale independently of the sky-line list.
