Open items
==========

The caveats and unfinished work stated through this document, collected in one place.
"Ticket" means the work is tracked elsewhere;
otherwise it remains with PIPE2D-1823 or a follow-up still to be filed.


Results not yet shown
---------------------

* **Before and after.** The tables compare the propagated calibrations with nothing:
  there is no column for master or for the production reduction.
* **Current fits.** The fits, figures and tables of :doc:`quality`,
  and the Run 26 demonstration (:doc:`run26`),
  were made with the code of November, before the trace correction
  (:ref:`traceCorrection`) and the later changes.
  Fits with the correction (8 December) agree with :numref:`tableDetectorMapFits` to about 10%,
  and a re-run of one Run 26 epoch with the correction agrees within 0.02 pix,
  but the chapters haven't been updated.
  The propagated imagePsf wasn't certified or used in the demonstration.
* **A test against arcs.** Run 26 has arcs (:doc:`psfMatchCalibs`).
  In the review, the arcs at the end of the run fell on the propagated maps
  to 0.03 pix in y in b and r and 0.08 pix in n,
  about half the scatter of the original reduction of the same arcs.
  That test belongs in :doc:`run26`.
* **Cost.** Run times are given per step (:doc:`running`), but not the total for a run,
  nor the per-exposure cost of the trace correction in ``reduceExposure``.
* **Science-ready spectra.** The Run 26 reductions were made without fiberNorms or skyNorms,
  and ``pfsMerged`` wasn't made.
  Whether the fiberNorms need to be re-measured with the propagated calibrations
  remains to be determined.


Failed checks not investigated
------------------------------

* n3: the reproduction rms exceeds its floor by more than 0.02 pix in 15 of 16 epochs;
  the n3 imagePsf hasn't been examined.
* b1--b4 in e09: the median offset of the target lines is beyond 0.1 pix.
* n: the target trace soften is 0.04--0.06 pix;
  the n arm hasn't been characterized as thoroughly as the others.
* SM4 at e12: a jump of about 2.3 pix in y in every arm,
  at the same time as a step of about 0.09 mm in the slit focus (:doc:`focus`).
* Run 26 fit with all the quartzes (:doc:`model`):

  * n4: the propagated imagePsf fails at the top of the detector,
    giving trace corrections of up to 2.5 pix that the detector correction absorbed
    (moving the map by up to 0.4 pix in x there).
    The trace correction now rejects corrections beyond 0.2 pix (:doc:`centroidBias`),
    but the psfMatch checks, which test medians, didn't flag it.
  * n2: traces on the arc exposures are offset by -0.10 to -0.12 pix from the lines,
    as flagged by ``TARGET_TRACE_DX`` in psfMatch,
    and the quartz traces scatter more than in the other n cameras (0.023 against 0.013--0.015 pix).
  * b1: shifts of up to 0.03 pix in x and 0.06 pix in y between arc exposures
    (not seen in b2), so its line residuals are worse than in Run 30.


Known limitations
-----------------

* **Over-estimated errors.** The line and trace errors are too large
  (PIPE2D-2056), so the soften values are lower limits (:doc:`introduction`).
* **Twilight exposures.** The per-exposure adjustment of the Run 26 twilights
  is offset by +11 to +15 km/s in r (:doc:`run26`);
  twilights reduced with the standard pipeline are wrong (PIPE2D-2080).
* **Order of the per-exposure adjustment.** Order 0, for the sake of the b arm
  (:doc:`model`); a better choice depends on the disperser state (PIPE2D-2075).
* **Near-degenerate y fit in b.** The smallest eigenvalue of the y fit in b is close to the
  truncation threshold; the y fit truncates to rank 38 of 39 in every iteration
  for every b camera in Run 30 and Run 26 (smallest eigenvalue 0.48--0.79 of the cutoff),
  and in no other arm.
* **Detector correction.** Incomplete on the larger bumps at the edges of the CCDs;
  only partly common to r and m in the interior;
  the independently fit right-CCD transforms of r and m differ by up to 0.16 pix in x and 0.28 pix in y
  (:doc:`model`, :doc:`quality`).
* **Offset between lines and traces in m** of about +0.02 pix (:doc:`quality`);
  whether the trace correction removes it hasn't been checked.
* **Trace correction.** Neglects the slope of the trace,
  the variation of the PSF over its height, and the light of neighboring fibers;
  none quantified (:doc:`centroidBias`).
* **Blue arm.** Uses the red-arm kernel, assuming the change is common to the arms;
  supported by the 27 January arcs in one epoch (:doc:`psfMatchCalibs`),
  not tested elsewhere.
  The borrowed kernel isn't matched by reference visit or ``doWarp`` in the code;
  the provenance headers record what was used.
* **Target-line scatter isn't checked.** The checks of ``psfMatchCalibs`` test the median offset
  of the target lines, not their scatter.
* **Reference sharpness.** The reference is used as the source whatever its focus
  (:ref:`psfMatchCalibsSharpness`).
* **imagePsf inputs.** Dense and sparse arcs are combined on the assumption that the
  hexapod moves between them were repeatable; the per-exposure focus measurement
  (PIPE2D-2064) could check this for Run 30.
* **Epochs.** Chosen from ``W_SHEXDT`` and local noon; the focus measurement (PIPE2D-2064)
  gives fewer and better epochs, and finds focus changes without a hexapod move.
* **Sky-line reference wavelengths** have per-line errors (0.5--1.8 km/s rms in m and n)
  that could be corrected in the line list.
* **Per-fiber slit offsets** differ between Run 30 and Run 26 (0.3--1 km/s rms);
  fitting them to the Run 26 sky data would remove them.
* **b2:** the grid pattern in the quartz traces, and the nightly varying b soften.


Presentation
------------

* Color scales saturate in several maps
  (:numref:`figResidualsDx`, :numref:`figResidualsDy`, and the n and b2 panels in :doc:`run26`),
  and the 128 pix bins hide the edge features.
* :numref:`figCentroidBiasData` is in millipixels on a ±250 scale for values within ±50,
  in a different style from the other figures,
  and has a row of bins near y = 900 at -100 millipixels or beyond that isn't explained.
