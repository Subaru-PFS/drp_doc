Demonstration: Run 26
=====================

We propagated the Run 30 detectorMaps and fiberProfiles
to the whole of Run 26 (January 2026)
with ``psfMatchCalibs``, for all 16 cameras,
and used them to reduce
582 sky exposures (6928 camera-visits),
88 quartz exposures (800 camera-visits)
and 3 twilight exposures.
This page summarizes the validation;
the full report is attached to `PIPE2D-1823`_.

.. _PIPE2D-1823: https://pfs-jira.naoj.org/jira/browse/PIPE2D-1823

In summary,
the propagated calibrations give positions good to a few hundredths of a pixel:

* **Sky lines:** median soften of at most 0.032 pix in x,
  and 0--0.074 pix in y
  (0--0.7 km/s in r, 0.7--0.8 km/s in m, 0.9--1.6 km/s in n, 1.3--2.6 km/s in b).
* **Quartz traces:** median soften of 0--0.04 pix in x;
  extracted quartz flux stable to 0.16--0.8%.
* **Twilight** solar features (b, r): medians of -2.1 to +0.9 km/s
  relative to the certified maps, with soften of 1.6--4.3 km/s.

Nearly all of the remaining residual is static,
and most of it does not come from the propagation:
it comes from the sky-line reference wavelengths
and from per-fiber slit offsets that differ between Run 30 and Run 26.


Setup
-----

**Epochs.**
Run 26 was split into 24 epochs at hexapod moves (from ``W_SHEXDT``) and at local noon.
This was overkill: measurements of the focus for each visit (:numref:`figFocusRun26`) show
that about half of the epochs have no change in focus from their neighbors
(see :doc:`psfMatchCalibs` for choosing epochs).
16 epochs had a suitable sky target;
the others borrow the calibrations of the nearest epoch.
The engineering night of 2026-01-08 (visits 136366..136727,
including raster scans and focus sweeps) was excluded.

**Calibrations.**
The Run 30 detectorMaps (:doc:`quality`) and imagePsfs (:doc:`fitImagePsf`)
were propagated to each epoch with ``psfMatchCalibs``,
using reference visits 148258 (r, b and n) and 150780 (m),
and certified for each epoch's validity range.
This demonstration was made before the trace centroids were corrected
to the frame of the line peaks (:ref:`the trace correction <traceCorrection>`),
so the propagated imagePsf was not certified or used.
The correction changes the trace positions in x by about 0.01 pix rms (for r1),
and at most about 0.03 pix
(:ref:`the offset between lines and traces <lineTraceOffset>`),
which is small compared with the x residuals below,
and doesn't affect y.
A re-run of one epoch (e08) with the correction (9 December)
gives shifts within 0.02 pix of those used here in all 16 cameras.

**Reductions.**
All exposures were reduced with ``reduceExposure``,
without fiberNorms or skyNorms (see :doc:`running`),
which adjusts the certified detectorMap for each exposure
with a constant (order 0) offset, fit to the sky lines and traces.
Unless stated otherwise,
the residuals below are relative to these *adjusted* per-exposure detectorMaps,
so a constant offset for an exposure doesn't appear.

**Line selection.**
Sky lines are selected as in the adjustment:
unflagged, status not ``BAD``, centroid errors below 0.15 pix
(equivalent to a signal-to-noise ratio of about 13),
and excluding lines near flagged lines.
Quartz traces use the same selection.

**Statistics.**
For each camera-visit we compute the median residual,
the robust rms (from the interquartile range),
and the soften about the median after iterative 4-sigma rejection
(the same calculation as the psfMatch target check).


psfMatch
--------

:numref:`figPsfMatchShifts` (in :doc:`focus`) shows the shifts measured by the kernels.
The kernel sums are 0.75 (m), 0.83 (r) and 0.96 (n) (medians).
The new detectorMaps reproduce the predicted peak shifts to within the floor set
by the difference between the target and reference calib detectorMaps
(about 0.01--0.05 pix rms),
except for n3, which exceeds its floor by more than 0.02 pix in 15 of its 16 epochs.
:numref:`figPsfMatchTarget` shows the residuals of the lines and traces
measured on each target exposure about its new detectorMap.

Three results fail the checks of :ref:`psfMatchCalibsChecks`
and haven't been investigated (they are listed in :doc:`openItems`):
the reproduction rms for n3, which exceeds its floor by more than 0.02 pix in 15 of 16 epochs;
the median offset of the target lines beyond 0.1 pix for b1--b4 in e09;
and the target trace soften of 0.04--0.06 pix for n.
(The target trace soften is zero for b, r and m,
but that reflects the over-estimated trace errors, not an absence of systematic error;
see :doc:`introduction`.)
The n arm has not yet been characterized as thoroughly as the others.

.. _figPsfMatchTarget:

.. figure:: figures/psfMatchTarget.png
   :width: 100%

   Soften of the lines (x and y) and traces (x) measured on each psfMatch target exposure
   about its new detectorMap, for each camera and epoch
   (points; color is the spectrograph), with the median (bar).
   Lines require a signal-to-noise ratio above 20.
   A soften of zero means only that the errors are at least as large as the scatter.


Sky lines
---------

.. list-table:: Sky lines about the adjusted per-exposure detectorMaps:
   soften (median and 90th percentile over visits),
   and the median robust rms (which includes the measurement noise).
   :header-rows: 1
   :widths: 10 10 12 12 12 12 12 10 10

   * - Camera
     - Visits
     - x soften (pix)
     - x soften 90% (pix)
     - y soften (pix)
     - y soften 90% (pix)
     - y soften (km/s)
     - x rms (pix)
     - y rms (pix)
   * - b1
     - 575
     - 0.000
     - 0.013
     - 0.034
     - 0.080
     - 1.3
     - 0.041
     - 0.064
   * - b2
     - 575
     - 0.021
     - 0.028
     - 0.046
     - 0.083
     - 1.8
     - 0.051
     - 0.075
   * - b3
     - 575
     - 0.000
     - 0.008
     - 0.066
     - 0.110
     - 2.6
     - 0.041
     - 0.092
   * - b4
     - 575
     - 0.000
     - 0.012
     - 0.040
     - 0.087
     - 1.6
     - 0.041
     - 0.067
   * - r1
     - 509
     - 0.000
     - 0.004
     - 0.000
     - 0.019
     - 0.0
     - 0.043
     - 0.046
   * - r2
     - 509
     - 0.016
     - 0.023
     - 0.022
     - 0.033
     - 0.7
     - 0.052
     - 0.052
   * - r3
     - 509
     - 0.000
     - 0.012
     - 0.018
     - 0.029
     - 0.6
     - 0.046
     - 0.052
   * - r4
     - 509
     - 0.002
     - 0.016
     - 0.012
     - 0.026
     - 0.4
     - 0.046
     - 0.048
   * - m1
     - 66
     - 0.000
     - 0.000
     - 0.037
     - 0.051
     - 0.7
     - 0.043
     - 0.063
   * - m2
     - 66
     - 0.018
     - 0.023
     - 0.043
     - 0.056
     - 0.8
     - 0.052
     - 0.067
   * - m3
     - 66
     - 0.000
     - 0.012
     - 0.047
     - 0.060
     - 0.8
     - 0.047
     - 0.068
   * - m4
     - 66
     - 0.001
     - 0.014
     - 0.038
     - 0.052
     - 0.7
     - 0.045
     - 0.061
   * - n1
     - 582
     - 0.016
     - 0.019
     - 0.040
     - 0.046
     - 0.9
     - 0.026
     - 0.046
   * - n2
     - 582
     - 0.032
     - 0.033
     - 0.049
     - 0.055
     - 1.1
     - 0.040
     - 0.057
   * - n3
     - 582
     - 0.017
     - 0.019
     - 0.074
     - 0.080
     - 1.6
     - 0.030
     - 0.079
   * - n4
     - 582
     - 0.024
     - 0.030
     - 0.045
     - 0.051
     - 1.0
     - 0.032
     - 0.052

The x soften is small everywhere (medians of at most 0.032 pix),
but half of the b, r and m medians are zero,
which reflects the over-estimated errors (:doc:`introduction`);
the robust rms (0.04--0.05 pix in x and 0.05--0.09 pix in y, including the measurement noise)
is the more reliable measure.
In y, r is best (medians 0--0.022 pix, at most 0.7 km/s),
m and n have 0.037--0.074 pix (0.7--1.6 km/s),
and b has 0.034--0.066 pix (1.3--2.6 km/s) with the largest spread between visits
(:numref:`figRun26SkySoften`).
The b spread is shared by all four spectrographs from night to night
(:numref:`figRun26SkySoftenTime`),
and b has only about 2300 usable line measurements per visit
(from a handful of sky lines),
so it reflects the sky rather than the calibrations.
Normalized by the measurement error combined with the soften,
the residuals are close to a unit Gaussian in the core,
with modest tails (:numref:`figRun26SkyHist`);
the robust rms is 0.90--0.96, below 1 even with the soften added,
which again says the errors are too large.

.. _figRun26SkySoften:

.. figure:: figures/run26_sky_soften.png
   :width: 100%

   Soften of the sky lines for each camera-visit
   (points; color is the spectrograph),
   with the median (bar) and interquartile range.

.. _figRun26SkySoftenTime:

.. figure:: figures/run26_sky_soften_time.png
   :width: 100%

   Soften of the sky lines against visit, for each arm (rows), in x (left) and y (right).

.. _figRun26SkyHist:

.. figure:: figures/run26_sky_histograms.png
   :width: 100%

   Sky-line residuals for each arm, pooled over visits,
   in pix and normalized by the measurement error combined with the visit's soften.
   The dashed curve is a unit Gaussian.


Static structure
----------------

For each camera, we average the residual of each (fiber, line) over visits
(after removing each visit's median), requiring at least 10 visits
(:numref:`figRun26StaticDy`).
This structure is static:
the means from the early (before e11) and late epochs correlate at 0.54--0.97,
and their rms (0.025--0.085 pix in y; 0.018--0.036 pix in x)
is 3--60 times the noise of the means.
We decompose it into a per-line part (median over fibers),
a per-fiber part (median over lines, after removing the per-line part),
and a remainder (:numref:`figRun26Components`).

**Per-line: the sky-line wavelengths.**
The per-line offsets are the same in all four spectrographs
(correlations of 0.73--1.00 between spectrographs),
with rms of 0.017 pix (0.5 km/s) in r, 0.034 pix (0.6 km/s) in m,
0.049 pix (1.1 km/s) in n and 0.045 pix (1.8 km/s, from only 8 lines) in b,
and per-spectrograph deviations of only 0.003--0.025 pix.
An error in the propagated calibrations would differ between spectrographs,
so these offsets come from the sky-line reference wavelengths
(relative to the arc-based wavelength scale).
This is the largest part of the y structure in m and n,
and could be removed by correcting the line list.

**Per-fiber: slit offsets.**
After removing the per-line part,
the per-fiber y offsets have rms of 0.008--0.034 pix
(up to about 0.08 pix near the ends of slit blocks),
largest in SM2 (0.019--0.029 pix in b2, r2, m2) and n3 (0.034 pix).
In SM2 and SM3 they are common to the b, r and m arms,
and of opposite sign in n (whose dispersion runs the opposite way in y;
:numref:`figRun26FiberArms`):
this is what a fiber displaced along the dispersion direction in the slit produces.
The twilights show the same pattern independently (:numref:`figRun26Twilight`).
Since the Run 30 offsets come from lamps and the Run 26 residuals from the sky,
a difference in illumination between lamps and sky could also produce them;
but the lamp arcs of 27 January (139728--139742) show per-fiber y offsets
of the same size (0.02--0.04 pix in SM2 and SM3),
correlated between b, r and n at 0.62--0.95.
These are therefore real per-fiber slit offsets that differ between Run 30 and Run 26,
by 0.3--1 km/s rms;
the smooth PSF-matching kernel can't represent them.
Fitting per-fiber slit offsets to the Run 26 sky data would remove them.

**Remainder:** 0.010--0.025 pix rms.

.. _figRun26StaticDy:

.. figure:: figures/run26_sky_static_dy.png
   :width: 100%

   Static y structure: the mean sky-line y residual over visits for each (fiber, line),
   at its position on the detector.

.. _figRun26Components:

.. figure:: figures/run26_sky_static_components_dy.png
   :width: 100%

   Per-line (left) and per-fiber (right) parts of the static y structure.

.. _figRun26FiberArms:

.. figure:: figures/run26_sky_static_fiber_arms.png
   :width: 100%

   Per-fiber y offsets for each arm of each spectrograph, with the sign of n flipped.
   The common pattern in SM2 and SM3 is a per-fiber slit offset
   along the dispersion direction.


Quartz exposures
----------------

**Trace positions.**
The quartz traces have a median x soften of 0--0.039 pix
about the adjusted detectorMaps (:numref:`figRun26QuartzSoften`).
The static structure (mean residual over visits per fiber and 1/32 of the detector height;
:numref:`figRun26QuartzStatic`) has an rms of 0.008--0.030 pix.
Most cameras show smooth, large-scale patterns of ±0.02--0.04 pix,
which are low-order differences that an order-0 adjustment doesn't remove,
and larger residuals in the top and bottom rows.
b2 shows a grid of blocks in both fiber and row of ±0.03--0.04 pix,
which looks like a detector feature.

**Flux stability.**
Each quartz spectrum is normalized by the median over fibers in each of 32 wavelength bins,
and then divided by the fiber's median over all quartzes.
The robust rms over visits of this ratio is 0.16--0.8%
(median over fibers and wavelength bins; :numref:`figRun26QuartzFlux`).
These variations don't come from the traces:
they rise steeply at the ends of the wavelength range,
where the quartz flux is low,
and have smooth patterns in fiber and wavelength that are the same in the b, r and m arms
of SM1 and SM4, rising towards the ends of the slit,
as expected from changes in the illumination of the fibers.

.. _figRun26QuartzSoften:

.. figure:: figures/run26_quartz_trace_soften.png
   :width: 100%

   Soften (top) and robust rms (bottom) of the quartz traces
   about the adjusted detectorMaps, for each camera-visit.

.. _figRun26QuartzStatic:

.. figure:: figures/run26_quartz_trace_static.png
   :width: 100%

   Static structure of the quartz traces:
   mean x residual over visits, per fiber and row bin.

.. _figRun26QuartzFlux:

.. figure:: figures/run26_quartz_flux_rms_map.png
   :width: 100%

   Quartz flux stability:
   robust rms over visits of the normalized flux, per fiber and wavelength bin.


Twilight exposures
------------------

The three twilight exposures (137356..137358)
were measured by centroiding solar absorption features against a solar template, in b and r
(the template ends at about 930 nm, so n isn't measured).
These three exposures, from one morning (11 January),
are the only check of the wavelength scale independent of the lamps and sky lines.

**About the certified maps** (without the per-exposure adjustment),
the median offsets are -2.1 to +0.9 km/s,
with soften of 1.6--4.3 km/s (median measurement errors of 0.5--1.7 km/s).
The structure with wavelength (:numref:`figRun26TwilightWavelength`)
is the same in all four spectrographs,
so it comes from telluric absorption and the template, not from the detectorMaps;
we attribute the largest feature (-20 km/s near 795 nm in r) to telluric absorption,
but haven't removed it from the figure.
The structure with fiber (±2--4 km/s; :numref:`figRun26Twilight`)
reproduces the per-fiber slit offsets found in the sky lines.

**About the adjusted maps,**
b agrees to within ±2.3 km/s,
but r is offset by +11 to +15 km/s (about 0.4 pix) in all four spectrographs.
The calibrations themselves are fine (they agree with the twilights within ±2 km/s);
the failure is in the per-exposure adjustment:
twilight spectra have few usable emission lines against the solar continuum,
so the order-0 adjustment is set by a few contaminated sky lines.
But it is the pipeline that a user runs that gets it wrong,
so twilight spectra reduced with the standard pipeline are offset by about 13 km/s in r.
Until the adjustment is fixed (PIPE2D-2080),
twilight velocities should be measured about the certified maps.
A fix could adjust twilights with the solar features,
not fit y when the lines are too few or too poor,
or skip the adjustment for twilights (keeping the certified map).

.. _figRun26TwilightWavelength:

.. figure:: figures/run26_twilight_wavelength_Cal.png
   :width: 100%

   Twilight velocity offsets about the certified detectorMaps, against wavelength.

.. _figRun26Twilight:

.. figure:: figures/run26_twilight_fiber_Cal.png
   :width: 100%

   Twilight velocity offsets about the certified detectorMaps, median per fiber.
   Compare the per-fiber sky-line offsets in :numref:`figRun26FiberArms`.


Conclusions
-----------

1. The propagated calibrations work for sky and quartz exposures:
   about the adjusted per-exposure maps,
   the sky lines have soften of at most 0.032 pix in x and 0--0.074 pix in y
   (median per camera; 0--2.6 km/s; robust rms 0.04--0.05 pix in x and 0.05--0.09 pix in y),
   the quartz traces 0--0.04 pix,
   and the twilights agree with the certified maps to within ±2 km/s.
   (The soften values are lower limits; see :doc:`introduction`.)
2. The residual is static, and mostly doesn't come from the propagation.
   The largest part in m and n comes from the sky-line reference wavelengths
   (common to all spectrographs; 0.5--1.8 km/s rms).
3. Per-fiber slit offsets along the dispersion direction
   differ between Run 30 and Run 26 by 0.008--0.034 pix rms,
   mostly in SM2 and SM3.
   Fitting per-fiber slit offsets to the Run 26 sky data would remove them.
4. Twilight exposures reduced with the standard pipeline are offset by about 13 km/s in r,
   because the per-exposure adjustment fails for them;
   this needs fixing before twilights are used for velocities (PIPE2D-2080).
5. The grid pattern in the b2 quartz traces,
   and the elevated, nightly varying b soften (few sky lines),
   are worth a closer look.
6. No science-ready spectrum has come out of the system yet:
   the reductions were made without fiberNorms or skyNorms,
   and ``pfsMerged`` wasn't made.
   Whether the fiberNorms need to be re-measured with the propagated calibrations
   remains to be determined.
7. Several checks failed and haven't been investigated
   (n3 reproduction, b1--b4 in e09, n trace soften).
   All the open items are collected in :doc:`openItems`.
8. Against the goal (positions good to a few hundredths of a pixel
   over the whole detector, for every exposure; :doc:`introduction`):
   x meets it (90th percentile of the sky-line soften over visits at most 0.033 pix),
   and so does y in r (at most 0.033 pix).
   y doesn't, for every exposure, in the other arms:
   the 90th percentile is 0.05--0.06 pix in m, 0.05--0.08 pix in n (0.08 in n3),
   and 0.08--0.11 pix in b (3--4 km/s), where the few sky lines are all redward of 557 nm,
   so most of the b detector isn't tested by them.
   Part of the y soften in m and n comes from the sky-line reference wavelengths (conclusion 2),
   and the soften values are lower limits.
