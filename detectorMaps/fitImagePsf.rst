Imaging PSF: fitImagePsf
========================

``FitImagePsfTask`` (``fitImagePsf.py``) fits a model of the 2D PSF
of a camera from arc exposures,
for calculating the peak-to-centroid bias (:doc:`centroidBias`)
and for correcting the trace centroids to the frame of the line peaks
(:ref:`the trace correction <traceCorrection>`).
The output is written as ``imagePsf_candidate`` (an ``lsst.afw.detection.Psf``),
and certified as the ``imagePsf`` calibration.
Because the detectorMap fit uses the imagePsf to correct the traces,
the imagePsf must be fit (and certified) before the detectorMap;
it needs only an approximate detectorMap (e.g., from the previous run),
which is adjusted to each exposure using the arc lines.


Approach
--------

Rather than writing a new PSF model,
we treat the arc lines as point sources in an ordinary image,
and use the LSST stack's PSF determination
(``lsst.meas.algorithms``, with the Piff determiner, ``lsst.meas.extensions.piff``).
The fiber core is undersampled
(FWHM about 3 pix including the fiber image),
and the wings of neighboring fibers overlap
(fibers are about 6.2 pix apart),
so we need isolated lines:

* **Sparse ("shaka") arcs.**
  In these exposures the cobras are moved so that only every fourth fiber is illuminated,
  with the others hidden behind their black spots
  (e.g., the pfsConfig design ``cobraHome-MOD4_group2``).
  The lit fibers are then about 25 pix apart,
  so each arc line is an isolated point source.
* **Line selection.**
  Lines are found in an "informed" way:
  we know where they are from the detectorMap, the pfsConfig and the line list,
  so we centroid them with ``CentroidLinesTask``
  (its new ``measureCatalog`` method returns the measurements as a ``SourceCatalog``),
  with the lit fibers chosen by ``centroidLines.selectFibers``.
  Lines are excluded if another reference line is within one stamp height
  (``computeExclusionRadius``),
  or if they are flagged ``NOT_VISIBLE``, ``BLEND``, ``SUSPECT`` or ``REJECTED``,
  or if their centroid or flux measurement failed.
  Some very bright lines are flagged ``NOT_VISIBLE`` (e.g., NeI 837.99 nm, which saturates),
  and the exclusion zone ignores them,
  so lines with a brighter ``NOT_VISIBLE`` line within the exclusion radius
  are also excluded (``doExcludeNearInvisible``).
* **Exposures.**
  The PSF is fit to the ``calexp``, which has had scattered light subtracted
  (scattered light would otherwise contaminate the wings of the PSF),
  so the pipeline includes ``reduceExposure``.
* **detectorMap.**
  The detectorMap for each exposure is first adjusted to that exposure
  with ``AdjustDetectorMapTask``,
  using all the lines in the line list,
  but not the traces (which can't be corrected without the imagePsf).
  The adjusted detectorMaps are written as ``detectorMap_imagePsf`` (for the QA).

Each line becomes a PSF candidate,
with a stamp of 19 × 19 pix,
and the candidates from all the input exposures are combined into one list
for a single Piff fit.
We use Piff's defaults except:
the stamp size (19 pix; it must match the candidate size, see below),
the model size (13 pix, so that the model includes the wings,
which are about 1% of the peak at 4--5 pix from the center),
the sampling (0.7, since the core is undersampled),
the maximum number of candidates (1000, rather than 300),
and the minimum unmasked fraction of a stamp (0.3, rather than 0.5).
The arc lines are concentrated in a few rows,
so if there are more candidates than the maximum,
they are selected evenly over 20 bins in rows (``candidateRowBins``)
rather than at random,
so the model is constrained over the whole detector.
Piff's spatial variation is second order.
Piff requires a WCS, so a dummy WCS (1 arcsec per pix) is attached.


Dense arcs in the blue
----------------------

.. PP: And also required in the NIR arm.

The sparse exposures are Ne arcs,
and Ne has no strong lines at the blue end of the b arm,
which leaves the PSF there unconstrained.
We therefore include a dense (all fibers lit) HgCd arc for b.
Similarly for n, Ne is sparse beyond about 1047 nm,
so we include a dense Ar arc,
which has 14 lines brighter than 1000 counts/s between 1047 and 1250 nm.

In a dense exposure, the stamp of each line includes the lines of the neighboring fibers.
These are masked:

* An exposure is classified as dense if the median separation of adjacent lit fibers
  is less than the stamp size (19 pix);
  the log reports "dense" or "sparse" for each exposure.
* For each candidate,
  every reference line on a neighboring fiber whose box
  (±3 pix in x, ±5 pix in y; ``neighborMaskHalfWidth``, ``neighborMaskHalfHeight``)
  overlaps the stamp is checked.
  To avoid mistaking the candidate's own wings for a neighbor,
  the neighbor is masked only if the flux in its column
  is significantly higher (``neighborPeakThreshold`` = 3 sigma)
  than in the column 2 pix closer to the candidate:
  the candidate's own light falls with distance from it,
  while the neighbor's light rises towards the neighbor.
  (This also leaves dark neighboring fibers unmasked.)
* Masking the neighbors leaves the wings of the dense candidates poorly constrained,
  which biases the fit.
  If there are both dense and sparse candidates,
  the number of dense candidates is therefore limited to
  ``denseCandidateRatio`` (default 1.0) times the number of sparse candidates,
  chosen at random.
  The dense candidates constrain the PSF where the sparse exposures have no lines,
  without dominating elsewhere.

In sparse exposures, the unlit fibers still carry a little of the arc light
(about 2% of the peak),
which is too faint to detect in an individual stamp, but contaminates the fit.
So in sparse exposures, the lines of every neighboring fiber are masked,
without the test for a peak (``doMaskSparseNeighbors``),
in a narrower box (±2 pix in x; ``sparseNeighborMaskHalfWidth``)
to preserve more of the candidate's own wings.

.. PP: I think we lean heavily (certainly for the dense exposures, but also somewhat for the sparse exposures too) on the fibers at the edge of blocks, which have no neighbors on one side.

The masking edits the stamp that Piff uses,
which is why the Piff stamp size must match the candidate size
(otherwise Piff re-extracts an unmasked stamp).


Inputs used for Run 30
----------------------

.. list-table:: Exposures used to fit the imagePsf for Run 30.
   :header-rows: 1
   :widths: 10 40 50

   * - Arm
     - Visits
     - Notes
   * - b
     - 149263 (shaka Ne), 148322 (dense HgCd, 45 s)
     - HgCd covers the blue end
   * - r
     - 149263 (shaka Ne)
     - Ne alone is sufficient
   * - m
     - 149881 (shaka Ne)
     - Ne alone is sufficient
   * - n
     - 149263 (shaka Ne), 148313 (dense Ar, 15 s)
     - Ar fills 1047--1250 nm

The dense arcs come from the detectorMap sequence,
which was taken before the Run 30 fiberProfiles sequences,
while the shaka arcs were taken after them.
Combining them relies on the hexapod moves being repeatable.

.. PP: note that we believe that in Run 30 the hexapod moves are indeed repeatable.

The fitted PSF size (the determinant radius, at the average position)
is 1.20--1.24 pix for b, 1.23--1.26 pix for r, 1.23--1.25 pix for m
and 1.22--1.26 pix for n,
from 3300--6200 candidates per camera
(these numbers are from the fit made before the changes to the stamp and model sizes
and to the selection and masking of candidates).


Quality assessment
------------------

``FitImagePsfQaTask`` is a second pipeline task
(the ``fitImagePsfQa`` task in ``fitImagePsf.yaml``;
the ``#fit`` subset omits it).
It rebuilds the candidates without redoing the (expensive) Piff fit, and writes:

* ``imagePsfQualityPlot``: the distribution of :math:`\chi^2` for used and reserved candidates,
  :math:`\chi^2` against radius and against flux,
  the stacked residual, and sample stamps.
* ``imagePsfSpatialPlot``: the PSF across the detector,
  and maps of its FWHM and ellipticity.
* ``imagePsfResidual``: each input exposure with the candidates subtracted.

Candidates are reserved from the fit with the stack's ``ReserveSourcesTask``,
selecting lines by a hash of visit, fiberId and wavelength,
so that the fit and the QA reserve the same lines.
The default reserve fraction is zero:
set ``reserve.fraction`` to the same value in both tasks to get held-out candidates.

The QA task uses the same selection and masking of candidates as the fit.
In the stacked residual,
pixels that are masked in most of the stamps (e.g., where the neighboring fibers are masked)
are shown in gray (``minStackFraction``),
since the mean of the few stamps in which they are unmasked is misleading.


Running
-------

``FitImagePsfTask`` works on all the input exposures for a camera at once,
so its quantum has no visit dimension,
and it can't look up the calibrations valid for each visit.
The ``calibsForVisit`` task (``CalibsForVisitTask``) in the pipeline
does that lookup for each visit,
and writes copies of the calibs with a visit dimension
(``detectorMap_forVisit``; and optionally ``fiberProfiles_forVisit``, ``imagePsf_forVisit``),
which the task reads as regular inputs.
The detectorMap of the first visit is used as the starting point for all of them.

With pipetask (for the Run 30 exposures above, b, r and m;
the n arm is run separately, with its own ISR collection;
see :doc:`running`)::

    pipetask --log-level pfs=INFO run --register-dataset-types \
        -b /work/datastore \
        -p '$DRP_STELLA_DIR/pipelines/fitImagePsf.yaml' \
        -i u/price/pipe2d-1823/20261116-calibs30,drpActor/reductions,PFS/defaults \
        -o u/price/pipe2d-1823/20261116-imagePsf \
        -d "(visit IN (149263, 148322) AND arm = 'b') OR (visit IN (149263) AND arm = 'r') OR (visit IN (149881) AND arm = 'm')" \
        -j 50 --skip-existing-in drpActor/reductions

The PSF is written as ``imagePsf_candidate``,
so an uncertified PSF can't be picked up as a calibration;
certify it as ``imagePsf`` with ``certifyImagePsfs.py``::

    certifyImagePsfs.py /work/datastore u/price/pipe2d-1823/20261116-imagePsf/<RUN> \
        u/price/pipe2d-1823/20261116-calibs30 --instrument PFS --begin-date 2026-08-24T00:00:00

The following lines in the log are useful indicators of the task's progress and success:

* "Visit N: adjusted detectorMap ..." (the per-exposure adjustment);
* "Visit N: k/n line measurements selected as PSF candidates; dense|sparse exposure ...";
* "Selected a/b candidates spread evenly over 20 bins in rows";
* "Using a/b candidates from dense exposures ...";
* "Fitted PSF (r1) size: ... pixels".

For development, the task can also be run without a butler with ``runTask.py``,
using the template in ``examples/runTask/FitImagePsfTask.py``
(edit the arm, spectrograph, and the lists of exposures and pfsConfigs)::

    runTask.py pfs.drp.stella.fitImagePsf.FitImagePsfTask \
        detectorMap:DetectorMap=detectorMap.fits \
        --extra FitImagePsfTask.py --output psf:psf.fits

.. PP: Strip all mentions of `runTask.py` from all the docs. It's for development use, and if you don't know how to use it, you shouldn't be using it.
