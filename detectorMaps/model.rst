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
   \rightarrow (u, v)
   \xrightarrow{\textrm{OpticsModel}} (x, y)
   \xrightarrow{\textrm{DetectorModel}} (p, q)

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
   :math:`u` (spatial, in units of fibers) and :math:`v` (spectral, in nm).
   The slit distortion is where the per-exposure adjustment goes
   (a low-order distortion, representing, e.g., a movement of the slit head).

   The reason for the scaling and unscaling is that
   JEG's optical model is defined for (fiberId, wavelength) :math:`\rightarrow (x, y)`,
   so the slit model must produce coordinates in units of fibers and nm;
   but we want the slit offsets and distortions in pixels,
   since they are measured from the data and pixels are the more natural scale.
   The preslit frame provides that.

2. **Optics model** (``OpticsModel``): slit coordinates to detector coordinates.
   The base is a grid of :math:`(u_k, v_k) \rightarrow (x_k, y_k)` from JEG's optical model.
   The optics distortions :math:`D_\mathrm{optics}` are applied to the :math:`(x, y)` grid points,
   and positions are interpolated (:math:`I`) on the distorted grid:

   .. math::

      (x_k, y_k) \leftarrow (x_k, y_k) + D_\mathrm{optics}(x_k, y_k), \qquad
      (x, y) = I\left[\{(u_k, v_k) \rightarrow (x_k, y_k)\}\right](u, v)

   This is where the main fitted distortion goes
   (a 2D polynomial of order 7, ``PolynomialDistortion``),
   along with the change in focus measured by ``psfMatchCalibs`` (an order-3 polynomial).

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

.. list-table:: Where each part of the detectorMap is measured, and what happens to it
   in the per-exposure adjustment (``AdjustDetectorMapTask``)
   and in the propagation through a change in focus (``PsfMatchCalibsTask``).
   :header-rows: 1
   :widths: 12 20 32 18 18

   * - Layer
     - Component
     - Measured by
     - Adjustment
     - psfMatchCalibs
   * - Slit
     - Per-fiber offsets
     - ``FitDetectorMapTask`` (``doSlitOffsets``), from the per-fiber residuals
       after removing the fitted optics distortion
     - Kept
     - Kept
   * - Slit
     - Distortion
     - ``AdjustDetectorMapTask``, for each exposure (order 0: a constant shift)
     - Replaced
     - Kept (the input has none)
   * - Optics
     - Distortion
     - ``FitDetectorMapTask`` (order 7);
       plus ``PsfMatchCalibsTask`` (order 3) for a change in focus
     - Kept
     - Order-3 distortion added
   * - Detector
     - Right CCD affine transform
     - ``FitDetectorMapTask`` (via ``MosaicPolynomialDistortion``)
     - Kept
     - Kept
   * - Detector
     - Distortion (``BSplineDistortion``)
     - ``FitDetectorMapTask`` (``doDetectorCorrection``), from quartz traces
     - Kept
     - Kept

Because ``AdjustDetectorMapTask`` replaces only the slit distortion,
the per-exposure adjustment preserves everything else,
including the focus correction added to the optics model by ``psfMatchCalibs``
and the detector correction.


Fitting
-------

The detectorMap is fit by ``FitDetectorMapTask`` (``fitDetectorMap.py``),
run through the ``detectorMap.yaml`` pipeline
(``MeasureCentroidsTask``, then ``FitDetectorMapTask``).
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
With the changes below, the same Run 26 sequence, with all its quartzes at default weights,
gives fits comparable to those of Run 30;
the quartz traces of each exposure lie within 0.006 pix of the fitted map.
The exceptions are n4 and n2, from their propagated imagePsfs,
and b1, which shifted between the arc exposures (:doc:`openItems`).
The fixes are listed below, roughly in order of importance.

**x and y are fit separately.**
x and y were fit together in a single matrix,
so the eigenvalue threshold used to solve it
(relative to the sum of the eigenvalues)
was set by the x measurements,
which are dominated by the traces:
with about 21 million traces, 17 of the 39 y modes were truncated, ruining the y fit.
The traces were coupled to the y distortion :math:`\delta y`
through the slope of the trace
(modeling the x position of a trace point as :math:`x - x_0 = \delta x - (dx/dy)\,\delta y`),
but that coupling is weak (the slope is at most about 0.016),
and is better handled exactly (see the next item).
Now x and y are fit separately, without the slope term,
so the y threshold is set by the arc lines alone.
The y fit can still be close to the threshold:
from the lines used in the 8 Dec fits,
the smallest y eigenvalue is 0.5--0.8 of the threshold in b1--b3
(so the weakest mode is truncated)
and 1.3--2.7 times it in r1, r3, m1 and n3
(from a reconstruction of the matrix by the PIPE2D-1823 review).
The solver now logs a warning when it truncates,
and ``minNumWavelengths`` counts only the arc lines
(the traces have a wavelength for each row).

**Traces are evaluated at their wavelength.**
The fitted distortion moves a trace along itself (in y) as well as across it (in x).
Each trace point is now evaluated at its wavelength (rather than its row),
which is updated from the previous iteration of the fit
(``traceIterations``, default 2 for the fit;
the per-exposure adjustment uses 1, since its order-0 distortion doesn't change the trace residuals).
This is exact, rather than a first-order approximation through the slope.
The error it removes is the trace slope times the y distortion,
so it matters most where the base detectorMap is furthest off in y:
for n1 (whose base detectorMap, from simulations, was off by up to about 9 pix in y),
it reduces the pattern in the quartz-trace residuals
from 0.023 to 0.001 pix rms.

**Detector correction.**
Effects fixed to the detector
(e.g., the epoxy bumps around the edges of the CCDs)
displace the traces by up to about 0.1 pix,
on scales too small for the polynomial distortion of the optics.
These are now fit as a ``BSplineDistortion`` in the ``DetectorModel``
(see :ref:`detectorCorrection`).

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
This changes every line and trace centroid in production,
along with their errors and the PSF fluxes of the lines,
not just those used in the detectorMap fit.
The line and trace centroiders both smooth with a Gaussian before measuring,
but used different widths (FWHM 1.5 and 2.0 pix),
both about half the real PSF width,
which biased them differently as a function of sub-pixel phase.
Both now use ``CENTROID_FWHM`` = 2.9 pix,
the width of the PSF measured in r1
(from the adaptive second moments of arc lines),
which is close to that of the other arms.
The width varies from camera to camera,
but the exact value doesn't matter much,
as long as it's the same for both centroiders.
In simulations with a realistic PSF,
this makes the sub-pixel-phase bias of the two centroiders the same (±0.004 pix),
and reduces the line-to-trace scatter from 0.0057 to 0.0023 pix.

**Traces corrected to the frame of the line peaks.**
The trace centroids are corrected to the frame of the line peaks using the imagePsf,
which changes the meaning of x in the detectorMap
(see :ref:`traceCorrection` below).


**Right CCD.**
The ``MosaicPolynomialDistortion`` and the ``DetectorModel``
normalize positions differently, and apply the right-CCD affine transform
at different points (before and after the distortion).
Both are now accounted for:
they had caused offsets of about 0.17 and 0.035 pix in y for the right CCD of b1.
The r and m arms of each spectrograph share their CCDs,
so their right-CCD transforms, fit independently, should be the same.
They are similar
(the transforms vary over the CCD by up to about 3 pix in x and 4 pix in y,
and differ by 1--11 pix between b and r, which use different CCDs),
but over the right CCD the r and m transforms differ by up to 0.16 pix in x
and 0.28 pix in y (in r3; at most 0.10 pix in y for the others),
which is much more than our goal.
We haven't determined the cause:
it may be the different line lists and illumination of the two arms
(m uses its own exposures),
since the transform is degenerate with the low orders of the optics distortion.

**Per-exposure adjustment.**
``AdjustDetectorMapTask`` now fits a constant offset (order 0) by default.
Higher orders aren't safe in the b arm:
the few sky lines there cover only the red end of the arm,
so the wavelength scale would be extrapolated over the blue end.
When the focus changes, a low-order polynomial isn't enough anyway
(see :doc:`focus`).
But order 0 can't follow a real change in scale:
on one Run 31 night, order 1 gives a lower sky-line y soften (by 0.003 pix) in every b and n camera-visit
(no difference in r, and 0.003 pix higher in m),
and on Run 30 quartz exposures the trace x scatter about the adjusted map is 0.074 (r) and 0.082 pix (m)
at order 0, against 0.056 and 0.059 at order 1,
following the stretch measured in PIPE2D-2064.
The choice of order is being revisited in PIPE2D-2075.
The adjustment also uses ``soften`` = 0.01 pix and ``doRejectBadLines``, as for the fit,
and its exclusion zone uses the measured fluxes of the lines,
so that a bright line isn't excluded because of a much fainter neighbor
(as for the line lists, above).

**Other fixes** include:
a fiber pitch that could be negative
(putting the preslit coordinates outside the range of the distortion fit);
slit offsets copied from a calib with a different sign convention;
using traces when measuring slit offsets;
reserving the same lines in every iteration of the fit;
outlier rejection of the reserved lines when computing their statistics
(the statistics without rejection are also recorded, as ``reservedAll*``);
and the fallback outlier rejection when traces dominate.


.. _traceCorrection:

Traces corrected to the frame of the line peaks
-----------------------------------------------

This changes what the x of the detectorMap means:
it was the trace peak, and is now the peak of the 2D image of a line.
Anything built on the detectorMap's x must use the same convention;
in particular, the fiberProfiles are measured relative to the traces of the detectorMap,
so they should be made with a detectorMap fit with the correction.

Even with the same smoothing, the line and trace centroiders measure different things.
``CentroidLinesTask`` measures the peak of the 2D image of a line,
while ``CentroidTracesTask`` measures the peak of a single row of a continuum,
which is the PSF summed over y.
Where the PSF's asymmetry in x varies with y, these differ,
by an amount that varies over the detector with the PSF.
Because the traces outnumber the lines by about 70--300 to 1 (:numref:`tableDetectorMapFits`),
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
where the core of the model has significantly negative pixels,
or where the correction is implausibly large),
the correction is interpolated from the reliable grid points.
For r1, this reduces the rms of the arc-line x residuals about the traces
from 0.010 to 0.008 pix (:doc:`quality`).
The correction is used wherever traces are measured:
in the detectorMap fit, the per-exposure adjustment (``reduceExposure``)
and ``psfMatchCalibs``.
If no imagePsf is available (or the correction fails), the traces are not corrected,
with a warning in the log;
whether they were corrected is recorded in the task metadata
(``centroidTraces`` ``psfCorrected``).
The correction neglects the slope of the trace,
the variation of the PSF over the height of the trace,
and the light of neighboring fibers;
none of these has been quantified.


.. _detectorCorrection:

Detector correction
-------------------

The detector correction is a ``BSplineDistortion``:
a tensor-product cubic B-spline in (x, y) for each of the x and y distortions,
with separate splines for regions in x
(the two CCDs of the optical cameras),
so that the correction can be discontinuous at the chip gap.
It is fit by ``FitDetectorCorrectionTask`` (``fitDetectorCorrection.py``):

* The x residuals of all the good traces (after the detectorMap fit) are used,
  not only those that survived the outlier rejection of the fit:
  that rejection is against the model without the correction,
  so it preferentially removes the traces that the correction is meant to fix.
  The median residual of each fiber is subtracted
  (which is degenerate with the slit offsets),
  and residuals larger than 0.3 pix are ignored.
* The residuals are averaged in 16 × 16 pix bins
  (requiring at least 5 measurements in a bin).
* Knots are spaced about every 64 pix in the interior,
  and about every 32 pix within 150 pix of the edges of the detector and the chip gap,
  where the epoxy bumps are.
* The spline is fit by sparse least squares,
  with penalties on the second differences of the coefficients (``smoothing``)
  and on the size of the coefficients (``damp``),
  which together take the correction smoothly to zero where there are no measurements.
* A first-order polynomial for each region is fit simultaneously and discarded,
  to keep large-scale gradients
  (which are degenerate with the distortion of the optics) out of the correction.

The detectorMap is fit, the correction is fit to its residuals,
and the detectorMap is refit with the correction
(``detectorCorrectionIterations``, default 1;
more iterations add further increments to the correction).
Only the x correction is fit;
the y splines are currently empty,
since only arc lines constrain y.
The arc lines are relatively sparse,
so a y correction would not be well constrained,
and would be difficult to separate from errors in the line lists.
``AdjustDetectorMapTask`` keeps the detector correction of its input detectorMap.

On r1 (two quartzes and the Ar, Kr, Ne and Xe arcs),
the correction reduces xSoften from 0.0040 pix to zero
(but see the caveat on soften in :doc:`introduction`),
and the robust rms of reserved quartz traces from 0.0120 to 0.0108 pix in the interior
and from 0.0374 to 0.0217 pix near the edges.
The edges are still twice the interior,
so the correction is incomplete on the larger bumps.
The review found that, before the correction was fit to all the good traces,
only 28% of the good traces were used in the final b1 fit
where the correction is 0.08--0.12 pix (85% elsewhere);
this has not yet been re-measured.
The fit takes about three times longer,
which is not expected to be a problem, since the detectorMap is fit only once per run.
The corrections for all cameras are shown in :numref:`figDetectorCorrections`.
