Peak-to-centroid bias
=====================

Why it's necessary
------------------

The arc and sky lines are centroided by ``CentroidLinesTask``
using ``SdssCentroid``:
the image is smoothed with a Gaussian (FWHM ``CENTROID_FWHM`` = 2.9 pix),
and the position is estimated from a local quadratic/quartic fit
to the peak of the smoothed image.
This estimates the position of the *peak*,
and is largely insensitive to broad or asymmetric structure in the wings of the PSF.
The flux-weighted first moment (the *centroid*) does include the wings.
For a symmetric PSF the two agree,
but the real PSF is not symmetric and varies across the detector,
so they differ by an amount that depends on the PSF.
:numref:`figCentroidBiasData` shows the difference measured directly from arc lines in r1.

This matters when the PSF changes.
The PSF-matching kernel (:doc:`psfMatch`) tells us how the *centroids* move:
by minus the first moment of the kernel.
But the detectorMap must predict where the *peaks* will be measured,
since that is how lines are measured when the detectorMap is fit and adjusted.
The peaks move by the centroid shift plus the *change* in the peak-to-centroid bias:

.. math::

   \Delta\mathbf{x}_\mathrm{peak}
   = \Delta\mathbf{x}_\mathrm{centroid}
   + \mathbf{b}(K \otimes P) - \mathbf{b}(P)

where :math:`P` is the PSF at the reference focus (from :doc:`fitImagePsf`),
:math:`K` is the PSF-matching kernel,
and :math:`\mathbf{b}` is the peak-to-centroid bias (peak minus centroid).
Even if the PSF changes only a little,
the change in its asymmetry shifts the peaks relative to the centroids,
and this shift varies over the detector with the PSF.

.. PP: Point out that b is a function of the PSF.

:numref:`figBiasChange` shows the size of the effect for r1
(SM1 had the largest changes in Run 26),
for the last epoch of Run 26 (target 139723) relative to Run 30 (reference 148258).
Apart from an overall offset (which the per-exposure adjustment would remove),
the change in the bias varies over the detector by 0.038 pix rms in x,
with a gradient of about ±0.1 pix across the detector (and extremes of -0.46 and +0.17 pix),
and by 0.016 pix rms in y,
with a pattern quite different from that of the centroid shift.
This is comparable to or larger than the accuracy we need,
so ignoring the change in the bias would leave errors of a few hundredths
to a tenth of a pixel.
(The horizontal bands in the y bias change come from the sub-pixel phase of the grid rows:
the peak estimate depends on the sub-pixel phase, as for real lines.)

The same figure shows the problem described in :doc:`focus`:
within this single epoch, the peak shift in x varies over the detector by 0.40 pix rms,
and not linearly.

.. _figBiasChange:

.. figure:: figures/biasChange_r1.png
   :width: 100%

   The change in line positions for r1 between Run 30 (reference 148258)
   and the last epoch of Run 26 (target 139723),
   on a grid over the detector, with the median removed:
   the centroid shift (minus the first moment of the PSF-matching kernel; left),
   the change in the peak-to-centroid bias (center),
   and their sum, the peak shift (right),
   in x (top) and y (bottom).
   The kernel is measured after warping the target with its production detectorMap,
   so these are the changes since the production detectorMap was made.
   Made with ``scripts/plotBiasChange.py``.

.. PP: The problem with this figure is that most of the information is buried in the colorbar scale, which varies from panel to panel: it's not obvious from a quick look at the figure that the left panel is different from the right panel.

.. _figCentroidBiasData:

.. figure:: figures/centroidBiasData_r1.png
   :width: 100%

   Difference between the position measured by ``SdssCentroid`` and the flux-weighted
   first moment of each arc line (over the line's footprint),
   averaged in bins, for r1 (visit 149263, Ne).
   Gray bins have fewer than 20 lines.
   The first moment of an individual line is noisy,
   so only the averages are meaningful.

.. PP: Where is this figure referenced in the text?
.. PP: Point out that this is a "shaka Neon": the unilluminated fibers allow us to measure the first moment without contamination from neighboring fibers (it's not normally possible otherwise).

calculatePeakToCentroidBias
---------------------------

``calculatePeakToCentroidBias`` (``centroidBias.py``) calculates :math:`\mathbf{b}`
at a set of positions,
for a PSF optionally convolved with a spatially varying kernel.
It measures the bias the same way that the pipeline measures lines:

1. The PSF is realized at each position, including its sub-pixel phase
   (the peak estimate of ``SdssCentroid`` depends on the sub-pixel phase).
2. If a kernel is given, it is realized at the same position (unnormalized)
   and applied as a correlation (as ``lsst.afw.math.convolve`` does),
   without cropping the result.
   For a ``PsfMatchTask`` kernel,
   the PSF must be that of the source (reference) exposure,
   and the result describes the PSF of the target.
   The normalization of the kernel doesn't matter:
   a uniform change in flux doesn't move a peak or centroid.
3. The *centroid* is the flux-weighted first moment of the realized image.
4. The *peak* is measured with ``SdssCentroid``
   (by default configured as in ``CentroidLinesConfig``),
   on a footprint built as ``CentroidLinesTask`` builds it
   (half-height 11 pix, half-width 3 pix),
   with a Gaussian PSF of FWHM ``CENTROID_FWHM`` attached for the smoothing.
   The peak pixel is searched for around the centroid
   (within ``peakSearch``), rather than the nominal position,
   since the kernel can include a large offset.
5. The bias is the peak minus the centroid, in x and y.
   NaN is returned where the centroid is meaningless
   (e.g., where the kernel sums to nearly zero).

``PsfMatchCalibsTask`` calls it through ``calculatePeakShifts``,
passing the configuration of its ``centroidLines`` subtask
(footprint size, centroid control, peak search and smoothing width),
so that the calculation matches how the lines are measured.

Tests (``tests/test_centroidBias.py``) check that:
a Gaussian PSF has zero bias at integer positions
(and less than 0.02 pix at sub-pixel positions);
an asymmetric kernel (a core plus an offset wing) moves the bias
towards the asymmetry, by more than 0.05 pix but less than the kernel's first moment;
and the result doesn't depend on a large offset in the kernel.


Correcting the traces
---------------------

The same approach corrects the trace centroids to the frame of the line peaks
(:ref:`the trace correction <traceCorrection>`).
``calculatePsfPeakOffsets`` (``centroidBias.py``) measures,
on realizations of the PSF at a set of positions,
both the line peak (as above)
and the trace peak:
the peak of the PSF summed over y,
measured as ``CentroidTracesTask`` measures it
(smoothing in x only, with FWHM ``CENTROID_FWHM``, and the same quartic correction).
The difference (line peak minus trace peak) is the correction to add to the trace positions.
This neglects the slope of the trace,
the variation of the PSF over its own height,
and the light of neighboring fibers.

``TracePeakCorrection`` calculates the correction on a grid
of 30 fibers × 20 rows (``psfNumFibers``, ``psfNumRows`` in ``CentroidTracesConfig``),
averaging the line peak over 4 sub-pixel phases in y (``psfNumPhases``),
and interpolates it (cubic spline in row, linear in fiberId).
Grid points where the PSF model is unreliable are replaced by interpolation:
rows beyond those covered by the PSF model's candidates (``psfRestrictRows``),
and points where the core of the model has pixels more negative than 2% of its peak
(``psfMaxCoreNegativity``; e.g., at the top of m1,
where the line-peak estimate would otherwise jump by up to 0.5 pix).

.. PP: What is TracePeakCorrection? This is the first mention. The capitalization makes it look like a class, but it calculates something so it's not?
