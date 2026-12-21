Demonstration: Run 26
=====================

The Run 30 calibrations were propagated to all of Run 26 (January 2026), for all 16 cameras,
and used to reduce 582 sky exposures (6928 camera-visits),
88 quartz exposures (800 camera-visits) and 3 twilight exposures.
This page gives the results, as a guide to what propagated calibrations achieve,
and describes how each test was made.
The full report is attached to `PIPE2D-1823`_.

.. _PIPE2D-1823: https://pfs-jira.naoj.org/jira/browse/PIPE2D-1823

In summary, about the adjusted per-exposure detectorMaps:

* **Sky lines:** median soften of at most 0.032 pix in x;
  in y, 0--0.022 pix in r (0--0.7 km/s), 0.037--0.047 pix in m (0.7--0.8 km/s),
  0.040--0.074 pix in n (0.9--1.6 km/s) and 0.034--0.066 pix in b (1.3--2.6 km/s).
* **Quartz traces:** median soften of 0--0.04 pix in x; extracted flux stable to 0.16--0.8%.
* **Twilight** (b, r): -2.1 to +0.9 km/s about the certified maps.

Nearly all of the remaining residual is static,
and comes mostly from the sky-line reference wavelengths
and from per-fiber slit offsets that differ between Run 30 and Run 26,
not from the propagation.
The goal of a few hundredths of a pixel for every exposure is met in x in all arms,
and in y in r;
in the other arms, the 90th percentile of the y soften over visits is
0.05--0.06 pix in m, 0.05--0.08 pix in n and 0.08--0.11 pix in b (3--4 km/s).


Setup
-----

* **Epochs:** 24, split at hexapod moves (``W_SHEXDT``) and at local noon.
  16 had a sky target; the others borrowed the calibrations of the nearest epoch.
  The engineering night of 2026-01-08 (visits 136366..136727) was excluded.
* **References:** 148258 (r, b and n) and 150780 (m).
* **Reductions:** ``reduceExposure`` without fiberNorms,
  with the order-0 per-exposure adjustment of the detectorMap, fit to the sky lines and traces.

These reductions were made without the trace correction.
It moves traces in x by about 0.01 pix rms and at most about 0.03 pix, and doesn't affect y:
expect the trace x values below to differ by up to about 0.01 pix with it, and the y values not at all.
The shifts of one epoch re-run with it agree within 0.02 pix in all 16 cameras.


Statistics
----------

All the tests use the same selection and statistics.

* **Selection:** lines (or trace points) that are unflagged, with status not ``BAD``,
  with a centroid error below 0.15 pix (a signal-to-noise ratio of about 13),
  and not near a flagged line, as in the per-exposure adjustment.
* **Residuals** are about the adjusted per-exposure detectorMap,
  so the constant offset of each exposure doesn't appear.
* For each camera-visit: the median residual;
  the robust rms (0.741 times the interquartile range), which includes the measurement noise;
  and the soften about the median after three iterations of 4-sigma rejection
  (``pfs.drp.stella.utils.math.calculateSoftening``, as in the psfMatch target check).
* Summaries over visits are the median and the 90th percentile of the per-visit values.


psfMatch jobs
-------------

The kernel sums were 0.75 (m), 0.83 (r) and 0.96 (n) (medians).
The new detectorMaps reproduce the predicted peak shifts to within their floors
(0.01--0.05 pix rms), except n3, which exceeds its floor by more than 0.02 pix in 15 of its 16 epochs.
Other results outside the expected ranges, not investigated:
the median offset of the target lines is beyond the 0.1 pix flag threshold for b1--b4 in e09;
the target trace soften is 0.04--0.06 pix for n;
and SM4 jumps by about 2.3 pix in y in every arm at e12,
at a step of about 0.09 mm in its focus (:numref:`figPsfMatchShifts`).
The propagated calibrations of these epochs were used, and the end-to-end tests below include them.


Sky lines
---------

**Method:** the statistics above, for the sky lines of each camera-visit
(``lines`` from ``reduceExposure``).
Normalize the residuals by the measurement error combined with the visit's soften:
they should be close to a unit Gaussian.

.. list-table:: Sky lines, by arm: ranges over the four cameras of
   the soften (median and 90th percentile over visits) and of the median robust rms.
   The numbers of visits are 575 (b), 509 (r), 66 (m) and 582 (n).
   :header-rows: 1
   :widths: 6 13 13 13 13 9 13 13

   * - Arm
     - x soften (pix)
     - x soften 90% (pix)
     - y soften (pix)
     - y soften 90% (pix)
     - y soften (km/s)
     - x rms (pix)
     - y rms (pix)
   * - b
     - 0--0.021
     - 0.008--0.028
     - 0.034--0.066
     - 0.080--0.110
     - 1.3--2.6
     - 0.041--0.051
     - 0.064--0.092
   * - r
     - 0--0.016
     - 0.004--0.023
     - 0--0.022
     - 0.019--0.033
     - 0--0.7
     - 0.043--0.052
     - 0.046--0.052
   * - m
     - 0--0.018
     - 0--0.023
     - 0.037--0.047
     - 0.051--0.060
     - 0.7--0.8
     - 0.043--0.052
     - 0.061--0.068
   * - n
     - 0.016--0.032
     - 0.019--0.033
     - 0.040--0.074
     - 0.046--0.080
     - 0.9--1.6
     - 0.026--0.040
     - 0.046--0.079

Half of the x soften medians in b, r and m are zero because the errors are over-estimated;
the robust rms (0.04--0.05 pix in x) is the more reliable measure there.
b has the largest spread between visits (:numref:`figRun26SkySoften`),
shared by all four spectrographs from night to night (:numref:`figRun26SkySoftenTime`):
with only a handful of sky lines (about 2300 measurements per visit), b follows the sky.
The b sky lines are all redward of 557 nm,
so they don't test the blue end of the b detector; the arcs do (below).
The normalized residuals are close to a unit Gaussian, with modest tails
(:numref:`figRun26SkyHist`).

.. _figRun26SkySoften:

.. figure:: figures/run26_sky_soften.png
   :width: 100%

   Soften of the sky lines for each camera-visit
   (points; color is the spectrograph), with the median (bar) and interquartile range.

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

**Method:** for each camera, average the residual of each (fiber, line) over visits,
after removing each visit's median, requiring at least 10 visits.
Check that it is static by comparing the means from the first and second halves of the run.
Decompose it into a per-line part (the median over fibers of each line),
a per-fiber part (the median over lines of each fiber, after removing the per-line part),
and a remainder.
Compare the per-line parts between spectrographs, and the per-fiber parts between arms.

**Result:** the structure is static
(correlation of 0.54--0.97 between the halves of the run),
with an rms of 0.025--0.085 pix in y and 0.018--0.036 pix in x.
Most of it doesn't come from the propagation (:numref:`figRun26Components`):

* **Per-line:** the same in all four spectrographs, so errors in the sky-line reference wavelengths:
  0.5--1.8 km/s rms, the largest part of the y structure in m and n.
* **Per-fiber:** 0.008--0.034 pix rms, largest in SM2 and n3,
  common to the arms of SM2 and SM3 and seen also in lamp arcs:
  fibers displaced along the dispersion direction in the slit, differently in Run 26 and Run 30.
  The smooth kernel can't represent them; fitting per-fiber slit offsets to the sky data would.
* **Remainder:** 0.010--0.025 pix rms.

.. _figRun26Components:

.. figure:: figures/run26_sky_static_components_dy.png
   :width: 100%

   Per-line (left) and per-fiber (right) parts of the static y structure of the sky lines.


Quartz exposures
----------------

**Trace positions.**
*Method:* the statistics above for the trace points of each quartz camera-visit,
and the static structure as for the sky lines,
in bins of fiber and 1/32 of the detector height.
*Result:* median x soften of 0--0.039 pix (:numref:`figRun26QuartzSoften`);
static structure of 0.008--0.030 pix rms (:numref:`figRun26QuartzStatic`),
mostly smooth patterns of ±0.02--0.04 pix that the order-0 adjustment can't remove,
and larger residuals in the top and bottom rows.
b2 shows a grid of blocks of ±0.03--0.04 pix, which looks like a detector feature.

**Flux stability** tests the fiberProfiles.
*Method:* normalize each extracted quartz spectrum by the median over fibers
in each of 32 wavelength bins,
and divide by the fiber's median over all the quartzes;
take the robust rms over visits of this ratio, for each fiber and bin.
*Result:* 0.16--0.8% (median over fibers and bins; :numref:`figRun26QuartzFlux`).
The variations rise at the ends of the wavelength range, where the flux is low,
and form smooth patterns in fiber and wavelength, common to the arms,
as expected from changes in the illumination of the fibers rather than errors in the profiles.

.. _figRun26QuartzSoften:

.. figure:: figures/run26_quartz_trace_soften.png
   :width: 100%

   Soften (top) and robust rms (bottom) of the quartz traces
   about the adjusted detectorMaps, for each camera-visit.

.. _figRun26QuartzStatic:

.. figure:: figures/run26_quartz_trace_static.png
   :width: 100%

   Static structure of the quartz traces: mean x residual over visits, per fiber and row bin.

.. _figRun26QuartzFlux:

.. figure:: figures/run26_quartz_flux_rms_map.png
   :width: 100%

   Quartz flux stability: robust rms over visits of the normalized flux, per fiber and wavelength bin.


Twilights
---------

Twilight spectra test the wavelength scale independently of the lamps and the sky-line list.

**Method:** centroid the solar absorption features against a solar template, in b and r
(the template ends at about 930 nm),
about the *certified* detectorMaps, without the per-exposure adjustment,
with ``measureTwilightOffsets`` (``pfs.drp.stella.twilight``),
using the solar template in ``drp_pfs_data``.

Plot the velocity offsets against wavelength (common to all spectrographs: template and telluric)
and against fiber (per-fiber slit offsets).

**Result** (137356..137358, one morning):
median offsets of -2.1 to +0.9 km/s, with soften of 1.6--4.3 km/s
(median measurement errors of 0.5--1.7 km/s).
The structure with wavelength is the same in all spectrographs
(:numref:`figRun26TwilightWavelength`;
the -20 km/s feature near 795 nm in r is telluric).
The structure with fiber (±2--4 km/s; :numref:`figRun26Twilight`)
reproduces the per-fiber offsets of the sky lines.

About the *adjusted* maps, r is offset by +11 to +15 km/s:
the order-0 adjustment fails for twilights,
which have few usable sky lines against the solar continuum (PIPE2D-2080).
Measure twilights about the certified maps.

.. _figRun26TwilightWavelength:

.. figure:: figures/run26_twilight_wavelength_Cal.png
   :width: 100%

   Twilight velocity offsets about the certified detectorMaps, against wavelength.

.. _figRun26Twilight:

.. figure:: figures/run26_twilight_fiber_Cal.png
   :width: 100%

   Twilight velocity offsets about the certified detectorMaps, median per fiber.


Arcs
----

Arcs test the detectorMap over the whole detector, independently of the sky,
including the blue end of b, which the sky lines don't reach.

**Method:** reduce the arcs of the run with the propagated calibrations of their epoch,
and apply the statistics above to the arc lines, about the adjusted maps.
In Run 26, the Ne, Kr and HgCd arcs of 27 January (139728--139742) were used.

**Result:** the 27 January arcs fall on the propagated maps to 0.03 pix in y in b and r,
and 0.08 pix in n,
about half the scatter of the original reduction of the same arcs.
The 16--17 b lines blueward of 557 nm have a y soften of 0.023--0.037 pix (0.9--1.5 km/s).
