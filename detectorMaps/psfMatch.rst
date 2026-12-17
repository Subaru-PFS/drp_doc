PSF matching: psfMatch
======================

``PsfMatchTask`` (``psfMatch.py``) measures a kernel that matches the PSF of one
spectrograph exposure (the *source*) to that of another (the *target*):
arc to arc, or sky to sky.
It is a subclass of ``lsst.ip.diffim``'s ``PsfMatchTask``,
using its delta-function kernel basis
and its kernel solver unchanged.
The basis is configured with regularization,
but upstream that reaches only the solves for the individual stamps
(used for diagnostics and stamp rejection),
not the spatial solve that makes the kernel:
the spatial solution is built from the unregularized normal equations.
It is well enough conditioned without
(condition numbers of :math:`6 \times 10^6` to :math:`8 \times 10^8` in Run 26).
What's different is how we choose and prepare the data that go into the fit,
since a spectrograph image is very different from the direct images that
``ip_diffim`` was designed for.

The source should have the sharper PSF,
since the kernel convolves the source and can't deconvolve it.
The kernel is fit to the overlap of the two images.
``psfMatchCalibs`` (:doc:`psfMatchCalibs`) calls the source the *reference*,
and always uses it as the source, whatever its focus;
see :ref:`psfMatchCalibsSharpness` for why that is acceptable.


Kernel model
------------

* **Basis:** delta functions, 9 × 9 pix (``kernelSize``).
  A 9 × 9 kernel can represent shifts of only about ±4 pix
  (less the width of the PSF change); see :ref:`psfMatchShift` for larger shifts.
* **Spatial variation:** a polynomial (order 1 by default;
  ``psfMatchCalibs`` uses order 3).
* **Background:** a third-order polynomial, fit simultaneously.
* **No PCA** (``usePcaForSpatialKernel = False``); see :ref:`psfMatchComb`.


Stamp selection
---------------

``ip_diffim`` selects isolated point sources with a star finder,
which suits a modest number of stars in a direct image.
A spectrograph image has tens of thousands of point sources (arc or sky lines)
packed into a regular grid, plus continuum.
Instead, we tile the whole overlap of the two images with stamps:

* The overlap is divided into stamps of 64 × 64 pix
  (``xStampSize``, ``yStampSize``), centered on the image.
* A stamp is rejected if either image has any pixel with one of the ``badMaskPlanes``
  (default ``SAT``, ``NO_DATA``, ``EDGE``):
  saturated lines and regions without data are not worth fitting around.
* A stamp is rejected if the lower of the peak per-pixel signal-to-noise ratios
  of the two images is below ``minPeakSignalToNoise`` (default 5).
* Optionally (``maxStamps``), a random subset of the surviving stamps is used,
  to bound the runtime while preserving the spatial coverage.

For other defects, rather than rejecting the whole stamp,
the affected pixels are excluded from the fit.
The kernel solver ignores the mask,
so excluded pixels are given a very large variance (:math:`10^{30}`)
in copies of the stamps;
the excluded region is grown by half the kernel size,
to account for the convolution.
Pixels are excluded for:

* any of ``excludeMaskPlanes`` (default ``BAD``, ``CR``, ``INTRP``);
* lines (given a line list and detectorMap) with any of the ``lineMaskStatus`` flags
  (default ``BAD``), within ``lineMaskRadius`` (3 pix);
  lines that are blended or otherwise bad corrupt the kernel;
* fibers selected by the ``maskFibers`` subtask
  (given a pfsConfig and detectorMap; default: ``FLUXSTD`` fibers),
  within ``fiberMaskRadius`` (5 pix) of the trace.
  Flux standards are bright stars whose spectra differ between two sky exposures;
  the faint science targets are essentially sky.

The log reports the number of stamps tiled, rejected for masks and signal-to-noise ratio,
and used, along with the fraction of pixels excluded.


.. _psfMatchComb:

The fiber comb
--------------

The fibers form a regular comb in x, about 6.2 pix apart,
and neighboring fibers (especially in sky exposures) have nearly the same spectra.
This makes anything that compares two images in x nearly degenerate
under a shift of one fiber pitch:
the kernel's weight can move by one fiber without changing the model,
and a wrong answer looks fine.
Only breaks in the comb distinguish the true shift from its aliases:
missing or dark fibers, the chip gap, and the ends of the slit.
We deal with this in two places.

**Kernel fit without PCA.**
Most stamps contain no break in the comb,
so their kernels are undetermined along the degenerate direction.
With PCA (the ``ip_diffim`` default),
the kernel of each stamp is solved independently,
and the stamps without a break feed arbitrary values along the degenerate direction
into the PCA basis,
biasing the kernel's x first moment and its x shape.
Without PCA, the normal equations of all the stamps are combined directly in the spatial fit,
so the stamps that contain breaks constrain the degenerate direction everywhere,
while all stamps constrain everything else.
On sky exposures validated against contemporaneous arcs,
this makes the kernel's x first moment consistent with the shift measured at the fiber pitch.

**Offset measurement with edge weights.**
When measuring an integer offset by cross-correlation (:ref:`psfMatchShift`),
the correlation is nearly periodic in x,
and an alias would silently put the result off by one fiber.
So:

* The x search is limited to less than half a fiber pitch
  (``maxOffsetX`` = 3 pix, i.e., ±3 pix against a pitch of 6.2 pix;
  ``maxOffsetY`` = 15 pix),
  so the nearest aliases are outside the search;
  the edge weights below protect against an alias within it.
* Fibers next to a break in the comb ("edge" fibers) are up-weighted.
  Breaks are found from the pfsConfig and detectorMap, not from the image:
  fibers whose ``fiberStatus`` means they carry no flux
  (``BROKENFIBER``, ``BLOCKED``, ``BLACKSPOT``, ``UNILLUMINATED``)
  or whose ``targetType`` is ``ENGINEERING`` or ``BLACKSPOT``;
  jumps in fiberId between neighboring traces
  (this is how the chip gap shows up, e.g., from about 315 to 339 in SM1,
  rather than as a gap in x);
  and the ends of the slit.
* The breaks on the left and right of a fiber are weighted separately.
  A fiber with a break on one side only suppresses the alias in that direction
  (shifted one pitch towards the break, it lands on nothing).
  We compute the correlation with each set of weights,
  normalize each, and take their minimum:
  the true offset correlates well with both,
  while each alias correlates poorly with at least one.
  The edge fibers get a fraction ``offsetEdgeFraction`` (default 0.5) of the total weight.
  A single combined weight barely helps.
* The log warns if the offset hits the limit of the search,
  or if the ratio of the best alias (at least 3 pix away in x) to the peak exceeds 0.9.

In tests with a synthetic comb (with broken, engineering and missing fibers and a chip gap),
searched widely enough (±8 pix) to include the aliases at ±6 pix,
the ratio of the best alias to the peak is above 0.9 without the edge weights,
and below 0.65 with them.
With the PFS pitch (6.2 pix) and the default search,
the offset is recovered for shifts up to the limit of the search (±3 pix).


Sky exposures
-------------

The kernel is meant to measure the change in the PSF,
but between two sky exposures the spectrum itself changes:
the continuum and the lines vary independently,
and the relative strengths of the sky lines change through the night.
Without correction, the kernel would absorb these changes.
Two options handle this
(both are on by default, and both apply to the copies used for the fit,
not to the image that is convolved):

* **Continuum filtering** (``doContinuumFilter``):
  a running median along each column (41 rows, ``continuumFilterRows``)
  is subtracted from both images,
  so that the kernel is determined by the lines.
  The low-order background of the kernel fit can't follow continuum structure
  on and between fibers.
* **Line-ratio scaling** (``doLineScale``, given a line list):
  for each line, we measure the ratio of the flux in the target to the flux in the source,
  summed over all fibers
  (in a box of ±3 pix in x and ±6 pix in y around each fiber's line,
  assuming the ratio is common to all fibers, as for sky).
  Lines with signal-to-noise ratio below 20 are ignored,
  and ratios more than 5 sigma from the median are rejected.
  The pixels of each line in the source (within 8 rows, on the nearest fiber)
  are then scaled by the line's ratio relative to the median ratio.
  The kernel sum then follows the median ratio,
  rather than the ratios of whichever lines dominate each part of the detector.
  On a pair of sky exposures, this reduces the variation of the kernel sum across the
  detector from 14% to about 1%.
  The ratios are returned as ``lineRatios``.

Pixels around FLUXSTD fibers are excluded, as described above.


.. _psfMatchShift:

Large shifts
------------

The kernel must span the shift between the source and target.
Two methods handle shifts larger than the kernel can represent:

* **Warping** (when detectorMaps for both images are given):
  the target is warped onto the source frame
  (each fiberId, wavelength moves from its position in the target detectorMap to its position
  in the source detectorMap), with Lanczos (order 3) resampling.
  This handles large shifts that vary over the detector.
  The resampling barely changes the PSF of a well-sampled image
  (the second moment of a Gaussian with sigma of 1 pix or more changes by less than 0.1%).
  The kernel then doesn't include the shift of the warp;
  the caller must add it (``calculateWarpShifts``).
  Pixels without data in the warped image are flagged ``NO_DATA``,
  which is one of the ``badMaskPlanes``,
  so stamps that touch them (along the edges of the detector) are rejected whole.
* **Integer offset** (``doOffset``, default):
  the offset is measured by cross-correlation of the (continuum-filtered) images,
  as described in :ref:`psfMatchComb`,
  the target is shifted onto the source,
  and the offset is folded back into the fitted kernel
  by embedding the basis in a larger kernel (``offsetKernel``).
  This runs after the warp too, taking up what the warp left
  (in Run 26, ±1 or ±2 pix in y for SM1, SM3 and SM4 in most jobs,
  and 1 pix in x for SM1 late in the run),
  so the kernel's shift includes the integer offset.
  As with the warp, pixels shifted in from outside the image are flagged ``NO_DATA``.


Outputs and helpers
-------------------

``PsfMatchTask.run`` returns:
the convolved source (``matchedExposure``),
the kernel (``psfMatchingKernel``, including any offset),
the background model,
the stamp-selection statistics (``selection``),
the line ratios (``lineRatios``),
the integer offset (``offset``),
and the warped target (``warpedTarget``).
The results can be pickled.

Note that ``lsst.afw.math.convolve`` is a correlation:
a kernel with first moment :math:`+\delta x` shifts the image by :math:`-\delta x`.

Helpers for inspecting the results in a notebook:

* ``calculateFirstMoments``: the kernel sum (zeroth moment) and first moments
  (relative to the kernel center) at given positions.
* ``plotFirstMoments``: maps of these over the image.
* ``plotSpatialKernel``: the kernel on a grid of positions.
* ``plotPsfMatchResult``: source, target, convolved source and difference,
  with linked pan and zoom.
