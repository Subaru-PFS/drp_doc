Validation and QA
=================

This page lists what we checked at each stage of the revised pipeline
to be sure that its products were good,
and what to check when running it again.
Results are on the pages for each stage
and, for the Run 26 reprocessing, in :doc:`run26`.

The checks fall into three kinds:

* **Algorithm tests:** unit tests and synthetic data,
  checking that each piece does what it should where the truth is known.
* **Product checks:** statistics and plots of each product,
  checked against expectations before the product is used by the next stage.
* **End-to-end checks:** measurements on the reduced data
  that don't depend on how the calibrations were made.

.. PP: Don't need to mention algorithm tests (here or anywhere below). We only need to mention checks that the user should do when running the pipeline, and checks/measurements that can be incorporated into the QA package.

Inputs
------

Before running anything, we checked the selection of exposures:

* **Epochs.** Every selected exposure has ``W_SHEXDT`` in its raw header,
  and the epochs it defines (:doc:`psfMatchCalibs`)
  agree with what we know of the hexapod moves in the run.
* **Selection.** The quartz and twilight exposures selected are those expected;
  no open-use science exposure was dropped as engineering;
  and the engineering night (focus sweeps and raster scans) is excluded.
* **Inputs exist.** Every selected exposure has an ISR product
  (``postISRCCD``) for every camera.

.. PP: Don't need to mention excluding the engineering night, or that the ISR products exist.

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
Their residuals have the same rms as those of the lines used in the fit
(to within 0.002 pix), so the fit is not overfitting.

**Residual maps** (:numref:`figResidualsDx`, :numref:`figResidualsDy`).
The residuals of the arc lines, binned over the detector,
show where the model is missing freedom.
For cameras with a poor y fit,
the per-line residuals separate three causes:

* errors in the reference wavelengths:
  per-line offsets that are the same in all four spectrographs
  (compare the rms between lines with the rms within lines);
* effects of brightness (saturation, non-linearity, persistence):
  a trend of the residual with flux;
* missing model freedom: structure in the maps.

For n, the reference wavelengths dominate.
In x, we compared the arc-line residuals with the trace residuals
(:numref:`figTraceResiduals`):
the large-scale structure in the arc lines (up to about 0.03 pix)
is an offset between lines and traces that comes from the way the two are centroided,
not from the model (:ref:`the offset between lines and traces <lineTraceOffset>`).
This led to the correction of the trace centroids using the imagePsf
(:ref:`the trace correction <traceCorrection>`).
When the correction is applied, the log reports its median, rms and range
("Corrected trace centroids to the line frame using the PSF"),
and how many grid points were replaced where the PSF model is unreliable;
check that it was applied for every camera.

**Detector corrections** (:numref:`figDetectorCorrections`).
The detector correction should describe the detector, not the optics or the slit,
so we checked that it behaves like a property of the detector:

* its largest features are at the edges of the CCDs (the epoxy blobs);
* the r and m corrections of the same spectrograph,
  which are measured independently on the same detector,
  are correlated (:numref:`tableCorrectionCorrelation`);
* the b corrections, measured on different detectors, are not correlated with r or m.


imagePsf
--------

**Fit statistics.**
For every camera:

* the PSF size (the determinant radius at the average position)
  is about 1.2--1.26 pix, and consistent between the spectrographs of each arm;
* the number of candidates is reasonable (3300--6200 per camera),
  including the dense candidates from HgCd in b and Ar in n;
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

**Algorithm** (``tests/test_centroidBias.py``):

* a Gaussian PSF has no bias at integer positions,
  and less than 0.02 pix at sub-pixel positions;
* an asymmetric kernel moves the bias towards the asymmetry,
  by more than 0.05 pix but less than the kernel's first moment;
* the result doesn't depend on a large offset in the kernel.

**Data.**
The bias measured directly on arc lines
(the ``SdssCentroid`` position minus the flux-weighted first moment;
:numref:`figCentroidBiasData`)
has a size and pattern over the detector comparable to that calculated from the imagePsf.


psfMatch
--------

**Algorithm:**

* **Fiber-comb aliasing:**
  on a synthetic comb (with broken, engineering and missing fibers and a chip gap),
  the ratio of the best alias to the true offset is above 0.9 without the edge weights,
  and below 0.65 with them (:doc:`psfMatch`).
* **Kernel first moment:**
  on sky exposures with contemporaneous arcs,
  the kernel's x first moment is consistent with the shift measured at the fiber pitch
  when the kernel is fit without PCA.
* **Line-ratio scaling:**
  on a pair of sky exposures,
  scaling the lines reduces the variation of the kernel sum across the detector
  from 14% to about 1%.
* **Warping:**
  Lanczos resampling changes the second moment of a Gaussian with sigma of 1 pix or more
  by less than 0.1%.

**Each job** (:ref:`the checks in psfMatchCalibs <psfMatchCalibsChecks>`):

* the kernel sum is about 0.7--1.5 (values outside 0.3--3 are flagged);
* the kernel shift (after the warp) is well within the half-width of the kernel;
* the new detectorMap reproduces the predicted peak shifts
  to within the floor set by the difference between the target and reference calib detectorMaps
  (an excess of more than 0.02 pix in quadrature is flagged);
* the lines and traces measured on the target about the new detectorMap
  have a median offset within 0.1 pix, and a small soften
  (:numref:`figPsfMatchTarget`);
* the soften of the adjustment of the reference detectorMap
  is similar to that of the detectorMap fit;
* every job has outputs for all four spectrographs.

.. PP: What part of the code flags kernel sums outside 0.3--3?

We plotted the kernel shifts against epoch for each camera (:numref:`figPsfMatchShifts`),
looking for jumps that don't correspond to hexapod moves,
and for disagreement between spectrographs.
Flagged jobs are listed in :doc:`run26`;
not all of them have been investigated.


Certification and calib lookup
------------------------------

A camera without a calib certified in our collection
quietly falls back to the production calibs.
So before reducing, we checked that
the ``detectorMap_calib`` and ``fiberProfiles``
(and now the ``imagePsf``) found for every (visit, camera) to be reduced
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
