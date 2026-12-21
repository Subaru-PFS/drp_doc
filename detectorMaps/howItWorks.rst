How it works
============

This page explains the parts of the system that bear on the choices in
:doc:`building` and :doc:`propagating`,
and lists its known limitations.
The details are in the docstrings of the tasks named.


The detectorMap
---------------

The detectorMap (``OpticalModelDetectorMap``) maps (fiberId, wavelength) to (x, y)
through three layers, each of which carries its own distortion.
The layers matter because the per-exposure adjustment and the propagation each change only one:

.. list-table:: The layers of the detectorMap.
   :header-rows: 1
   :widths: 14 30 28 28

   * - Layer
     - Fit by ``fitDetectorMap``
     - Per-exposure adjustment
     - ``psfMatchCalibs``
   * - Slit
     - Per-fiber offsets
     - Replaces the slit distortion (a constant shift)
     - Kept
   * - Optics
     - Order-7 polynomial distortion
     - Kept
     - Adds an order-3 polynomial distortion
   * - Detector
     - Right-CCD transform (b, r, m); detector correction
     - Kept
     - Kept

So the per-exposure adjustment keeps the change of focus added by ``psfMatchCalibs``,
and the detector correction.

The fit uses arc lines (x and y) and quartz traces (x only).
The traces outnumber the lines by 80--330 to 1, so they set x;
y comes from the lines alone.
The **detector correction** is a B-spline in x, fit to the trace residuals,
for distortions fixed to the silicon (mostly epoxy blobs at the edges of the CCDs),
so it is common to all epochs.


A change of focus
-----------------

Each spectrograph module has one hexapod, which moves the slit,
so a change of focus is common to all the arms of the module.
It has two effects:

* **The light moves,** by up to a few tenths of a pixel in a pattern over the detector
  (0.40 pix rms in x in the worst Run 26 epoch, for r1).
* **The PSF changes,** so the fiberProfiles no longer match,
  and the line *peaks* that the pipeline measures move relative to the line *centroids*:
  the peak-to-centroid difference depends on the asymmetry of the PSF.

``psfMatchCalibs`` measures a kernel that convolves the reference PSF to match the target
(``PsfMatchTask``, built on ``lsst.ip.diffim``, with a third-order spatial variation).
The centroids move by the first moment of the kernel;
the peaks move by that plus the change in the peak-to-centroid difference,
calculated from the reference imagePsf and the kernel
(:numref:`figBiasChange`; up to about 0.1 pix).
A third-order polynomial fit to the peak shifts on a grid becomes the new optics distortion;
the fiberProfiles are convolved with the kernel and moved to the new traces;
and the imagePsf is convolved with the kernel.

Points that bear on the choices in :doc:`propagating`:

* **The warp.** A 9 × 9 pix kernel can represent shifts of only a few pixels,
  so the target is first warped onto the reference using the target's calib detectorMap.
  The kernel measures the change from that detectorMap,
  which must therefore be close to the truth for the target:
  the production calibration, not a propagated one.
* **The same kind of lines.** The kernel matches emission lines,
  so the reference and target must both be sky, or both arcs of the same lamp.
  For sky, the continuum is filtered out, and the line ratios are rescaled to follow the sky.
* **The blue arm** has too few sky lines for a kernel,
  so it uses the kernel of the red arm of the same module,
  evaluated at the same pixel position.
  This relies on the change of focus being common to the arms.

.. _figBiasChange:

.. figure:: figures/biasChange_r1.png
   :width: 100%

   The change in line positions for r1 between Run 30 (148258) and the last epoch of Run 26 (139723),
   with the median removed:
   the centroid shift (left), the change in the peak-to-centroid difference (center),
   and their sum, the peak shift (right), in x (top) and y (bottom).


Known limitations
-----------------

Besides those found in Run 26 (:doc:`run26`):

* **Order-0 adjustment.** The per-exposure adjustment fits only a constant offset,
  because the few b sky lines cover only its red end,
  so it can't follow a change of scale (PIPE2D-2075).
* **The n arm** is less well characterized than the others.
* **The trace correction** neglects the slope of the trace,
  the variation of the PSF over its height, and the light of neighboring fibers.
* **The detector correction** is incomplete on the largest epoxy blobs.
