The detectorMap model
=====================

Layers
------

The current detectorMap implementation is the ``OpticalModelDetectorMap``
(introduced in PIPE2D-1826).
It follows the light path from the slit to the pixels as a series of layers,
each of which can carry its own distortions:

.. math::

   (\mathrm{fiberId}, \lambda)
   \xrightarrow{\textrm{SlitModel}} (\xi, \eta)
   \rightarrow (s, w)
   \xrightarrow{\textrm{OpticsModel}} (x, y)
   \xrightarrow{\textrm{DetectorModel}} (p, q)

.. PP: (s,w) is new. I guess OpticalModel.h refers to "(spatial,spectral)", so that's not an unreasonable jump. But (s,w) don't naturally go together. How about "(u,v)"? (I think that is actually used in GridTransform).

1. **Slit model** (``SlitModel``): spectrograph coordinates to slit coordinates.
   The fiberId and wavelength are scaled to pixels
   (with the mean fiber pitch, in pix per fiber, and the mean dispersion, in nm per pix),
   giving the "preslit" coordinates :math:`(\xi, \eta)`.
   Per-fiber slit offsets :math:`(\Delta\xi_f, \Delta\eta_f)` (in pix) are added,
   followed by any slit distortions :math:`D_\mathrm{slit}`:

   .. math::

      (\xi, \eta) \leftarrow (\xi, \eta) + (\Delta\xi_f, \Delta\eta_f), \qquad
      (\xi, \eta) \leftarrow (\xi, \eta) + D_\mathrm{slit}(\xi, \eta)

   The result is converted back to slit units:
   :math:`s` (in units of fibers) and :math:`w` (in nm).
   The slit distortion is where the per-exposure adjustment goes
   (a low-order distortion, representing, e.g., a movement of the slit head).

.. PP: point out that the JEG optics model is defined for (fiberId,wavelength) --> (x,y), so the slit model needs to produce coordinates in units of fibers and nm, not pixels. However, we want the slit offsets in pixels (because they are measured from the data, and it's a more natural scale), which is the reason for the "preslit" frame (scaling and then unscaling).

2. **Optics model** (``OpticsModel``): slit coordinates to detector coordinates.
   The base is a grid of :math:`(s, w) \rightarrow (x, y)` from JEG's optical model
   (the "bootstrap" detectorMaps in ``drp_pfs_data``).
   The optics distortions :math:`D_\mathrm{optics}` are applied to the :math:`(x, y)` grid points,
   and positions are interpolated on the distorted grid.
   This is where the main fitted distortion goes
   (a 2D polynomial of order 7, ``PolynomialDistortion``),
   along with the change in focus measured by ``psfMatchCalibs`` (an order-3 polynomial).

.. PP: Remove mention of "bootstrap".
.. PP: Can you include a bit of math here, for consistency with the other layers?

3. **Detector model** (``DetectorModel``): detector coordinates to pixel coordinates.
   For the optical cameras (b, r, m), the detector consists of two CCDs.
   The left CCD defines the frame,
   and the right CCD has an affine transform relative to it
   (accounting for the chip gap and small differences in rotation and position).
   For the NIR cameras (n), this is the identity.
   Then the detector distortions :math:`D_\mathrm{det}` are applied in the pixel frame:

   .. math::

      (p, q) = A(x, y) + D_\mathrm{det}\left(A(x, y)\right)

   where :math:`A` is the affine transform (identity for the left CCD and for n).
   **New in PIPE2D-1823:** the detector distortion is an empirical correction for
   distortions fixed to the silicon,
   represented as a ``BSplineDistortion`` (see :ref:`detectorCorrection` below).

Each layer has its own job,
and the layered structure matters for how the detectorMap is updated:

.. list-table:: Where each part of the detectorMap is measured.
   :header-rows: 1
   :widths: 20 30 50

   * - Layer
     - Component
     - Measured by
   * - Slit
     - Per-fiber offsets
     - ``FitDetectorMapTask`` (``doSlitOffsets``), from many exposures
       combined by ``GatherSlitOffsetsTask``
   * - Slit
     - Distortion
     - ``AdjustDetectorMapTask``, for each exposure (order 0: a constant shift);
       replaced, not accumulated
   * - Optics
     - Distortion
     - ``FitDetectorMapTask`` (order 7);
       plus ``PsfMatchCalibsTask`` (order 3) for a change in focus
   * - Detector
     - Right CCD affine transform
     - ``FitDetectorMapTask`` (via ``MosaicPolynomialDistortion``)
   * - Detector
     - Distortion (``BSplineDistortion``)
     - ``FitDetectorMapTask`` (``doDetectorCorrection``), from quartz traces

.. PP: Don't mention `GatherSlitOffsetsTask` here: it's an implementation detail to work around `PipelineTask` limitations when we are NOT measuring the slit offsets. The slit offsets are measured from per-fiber residuals after removing the optics distortion fit (see `fitDetectorMap.py`).

Because ``AdjustDetectorMapTask`` replaces only the slit distortion,
the per-exposure adjustment preserves everything else,
including the focus correction added to the optics model by ``psfMatchCalibs``
and the detector correction.


Fitting
-------

The detectorMap is fit by ``FitDetectorMapTask`` (``fitDetectorMap.py``),
run through the ``detectorMap.yaml`` pipeline
(``MeasureCentroidsTask``, ``GatherSlitOffsetsTask``, ``FitDetectorMapTask``).
It uses two kinds of measurement:

* **Arc lines**, measured in both x and y.
  These are centroided by ``CentroidLinesTask`` (with ``SdssCentroid``).
* **Traces**, measured only in x,
  from continuum sources (quartz lamps) by ``CentroidTracesTask``.
  These are very numerous
  (about 20 million measurements per camera for a typical detectorMap sequence)
  and have high signal-to-noise ratio.
  They are corrected to the frame of the arc-line peaks using the imagePsf
  (see :ref:`the trace correction <traceCorrection>` below),
  so the imagePsf must be fit before the detectorMap.

The fit iterates:
fit the optics distortion (and right-CCD affine transform),
measure slit offsets (if ``doSlitOffsets``),
fit the detector correction (if ``doDetectorCorrection``),
and reject outliers.
10% of the lines (``reserveFraction``) are reserved from the fit for validation.
The ``detectorMap.yaml`` pipeline turns on both the slit offsets and
the detector correction by default
(the latter needs the plentiful traces that come with the slit-offsets data).


Changes in PIPE2D-1823
----------------------

PIPE2D-1823 started from a puzzling observation:
adding more quartz exposures to a detectorMap fit
(nine in the Run 26 detectorMap sequence, rather than the usual two or three)
made the fit *worse*.
More data should not make a fit worse,
so this indicated a problem with the model or the fitting.
The fixes are listed below, roughly in order of importance.

**Traces don't constrain the y distortion.**
The distortion fit used to model the x position of a trace point as
:math:`x - x_0 = \delta x - (dx/dy)\,\delta y`,
using the slope of the trace to constrain the y distortion :math:`\delta y`
from the x positions of the traces.
But a continuum source has no spectral features,
so a shift in y doesn't change the measured x position of a trace at a given row;
and in any case the coupling through the slope (at most about 0.016) is weak.
Worse, x and y were fit together in a single matrix,
so the eigenvalue threshold used to solve it was set by the x measurements,
which are dominated by the traces:
with about 21 million traces, 17 of the 39 y modes were truncated, ruining the y fit.
Now x and y are fit separately, without the slope term.

**Traces are evaluated at their wavelength.**
The fitted distortion moves a trace along itself (in y) as well as across it (in x).
Each trace point is now evaluated at its wavelength (rather than its row),
which is updated from the previous iteration of the fit
(``traceIterations``, default 2).
This is exact, rather than a first-order approximation through the slope.
For n1, this reduces the pattern in the quartz-trace residuals
from 0.023 to 0.001 pix rms.

.. PP: Can we quote the improvement for r1, instead of n1?

**Detector correction.**
Effects fixed to the detector
(e.g., the epoxy bumps around the edges of the CCDs, tree rings)
displace the traces by up to about 0.1 pix,
on scales too small for the polynomial distortion of the optics.
These are now fit as a ``BSplineDistortion`` in the ``DetectorModel``
(see :ref:`detectorCorrection`).

.. PP: We haven't found evidence for tree rings.

**Robust rejection of bad reference lines.**
A misidentified or blended line measured with high signal-to-noise ratio can
drag the fit, so that the rejection (being relative to the fit) rejects good lines instead.
``rejectBadLines`` (``doRejectBadLines``, now on by default)
compares each line's median spectral residual
with the median over all lines,
and rejects lines that depart by more than
:math:`\max(\textrm{rejection} \times \textrm{MAD}, 0.05\,\textrm{pix})`.
The default softening applied during the fit (``soften``)
was increased from 0.003 to 0.01 pix,
so that a single very bright line can't dominate its neighbors.

**Line lists.**
Lines without a detected intensity (zero or NaN) in line lists with measured intensities
are flagged ``NOT_VISIBLE``,
since they can be centroided on a neighboring feature
(e.g., KrI 823.115 nm lands on XeI 823.390 nm in the Kr lamp).
A bright line is no longer excluded (``BLEND``) because of a much fainter neighbor
(``exclusionMinRelativeIntensity``, default 0.05);
for example, HgI 404.771 nm was lost because of the 70 times fainter ArI 404.556 nm,
leaving the bottom ~430 rows of b1 without arc lines.

**Consistent centroiding.**
The line and trace centroiders both smooth with a Gaussian before measuring,
but used different widths (FWHM 1.5 and 2.0 pix),
both about half the real PSF width,
which biased them differently as a function of sub-pixel phase.
Both now use ``CENTROID_FWHM`` = 2.9 pix,
the measured width of the PSF.
In simulations with a realistic PSF,
this makes the sub-pixel-phase bias of the two centroiders the same (±0.004 pix),
and reduces the line-to-trace scatter from 0.0057 to 0.0023 pix.

.. PP: The width is as measured from r1, I believe. Point out that the exact width will vary from camera to camera, but that the exact value doesn't matter much, as long as it's the same for both centroiders.

.. _traceCorrection:

**Traces corrected to the frame of the line peaks.**
Even with the same smoothing, the line and trace centroiders measure different things.
``CentroidLinesTask`` measures the peak of the 2D image of a line,
while ``CentroidTracesTask`` measures the peak of a single row of a continuum,
which is the PSF summed over y.
Where the PSF's asymmetry in x varies with y, these differ,
by an amount that varies over the detector with the PSF.
Because the traces outnumber the lines by about 100 to 1,
the fit follows the traces,
and the lines are left with large-scale x residuals of a few hundredths of a pixel
(:numref:`figResidualsDx`; see :ref:`the offset between lines and traces <lineTraceOffset>`).
So ``CentroidTracesTask`` now corrects each trace centroid
to the frame of the line peaks (``doCorrectPsf``, default on),
using the imagePsf (:doc:`fitImagePsf`) of the exposure.
The correction (line peak minus trace peak) is calculated on a grid of fibers and rows
by measuring both peaks, with the same estimators as the pipeline,
on realizations of the PSF
(``calculatePsfPeakOffsets`` and ``TracePeakCorrection`` in ``centroidBias.py``),
and interpolated.
Where the PSF model is unreliable
(rows beyond those covered by its candidates,
or where the core of the model has significantly negative pixels),
the correction is interpolated from the reliable grid points.
For r1, this reduces the rms of the arc-line x residuals about the traces
from 0.010 to 0.0075 pix.
The correction is used wherever traces are measured:
in the detectorMap fit, the per-exposure adjustment (``reduceExposure``)
and ``psfMatchCalibs``.
If no imagePsf is available, the traces are not corrected,
with a warning in the log.

**Right CCD.**
The ``MosaicPolynomialDistortion`` and the ``DetectorModel``
normalize positions differently, and apply the right-CCD affine transform
at different points (before and after the distortion).
Both are now accounted for:
they had caused offsets of about 0.17 and 0.035 pix in y for the right CCD of b1.

.. PP: Can you check that the right-CCD affine transformation is consistent between the r and m arms on the same spectrograph module? They are measured independently, but they should be the same, since they are the same CCDs.

**Per-exposure adjustment.**
``AdjustDetectorMapTask`` now fits a constant offset (order 0) by default.
When the focus doesn't change, the system is very stable,
so higher-order terms only add noise;
and when it does change, a low-order polynomial isn't enough anyway
(see :doc:`focus`).

**Other fixes** include:
a fiber pitch that could be negative
(putting the preslit coordinates outside the range of the distortion fit);
using traces when measuring slit offsets;
outlier rejection of the reserved lines when computing their statistics;
and the fallback outlier rejection when traces dominate.


.. _detectorCorrection:

Detector correction
-------------------

The detector correction is a ``BSplineDistortion``:
a tensor-product cubic B-spline in (x, y) for each of the x and y distortions,
with separate splines for regions in x
(the two CCDs of the optical cameras),
so that the correction can be discontinuous at the chip gap.
It is fit by ``FitDetectorCorrectionTask`` (``fitDetectorCorrection.py``):

* The x residuals of the traces (after the detectorMap fit) are used,
  after subtracting the median residual of each fiber
  (which is degenerate with the slit offsets).
  Residuals larger than 0.3 pix are ignored.
* The residuals are averaged in 16 × 16 pix bins
  (requiring at least 5 measurements in a bin).
* Knots are spaced every 64 pix in the interior,
  and every 32 pix within 150 pix of the edges of the detector and the chip gap,
  where the epoxy bumps are.
* The spline is fit by sparse least squares,
  with penalties on the second differences of the coefficients (``smoothing``)
  and on the size of the coefficients (``damp``),
  which together take the correction smoothly to zero where there are no measurements.
* A first-order polynomial for each region is fit simultaneously and discarded,
  to keep large-scale gradients
  (which are degenerate with the distortion of the optics) out of the correction.

The fit alternates between fitting the detectorMap and adding an increment to the correction
(``detectorCorrectionIterations``).
Only the x correction is fit;
the y splines are currently empty,
since only arc lines constrain y.
``AdjustDetectorMapTask`` keeps the detector correction of its input detectorMap.

.. PP: And point out that the arc lines are relatively sparse, so the y correction is not well constrained, and would be difficult to separate from linelist problems.

On r1 (two quartzes and the Ar, Kr, Ne and Xe arcs),
the correction reduces xSoften from 0.0040 pix to zero,
and the robust rms of reserved quartz traces from 0.0120 to 0.0108 pix in the interior
and from 0.0374 to 0.0217 pix near the edges.
The fit takes about three times longer.
The corrections for all cameras are shown in :numref:`figDetectorCorrections`.

.. PP: The longer fit times are not expected to be a problem, since this fit is done only once per run.
