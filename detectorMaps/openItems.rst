Open items
==========

The caveats and unfinished work stated through this document, collected in one place.
"Ticket" means the work is tracked elsewhere;
otherwise it remains with PIPE2D-1823 or a follow-up still to be filed.


Results not yet shown
---------------------

* **Before and after.** The tables compare the propagated calibrations with nothing:
  there is no column for master or for the production reduction.
* **Current code for Run 26.** The Run 26 demonstration (:doc:`run26`)
  was made with the code of November, before the trace correction
  (:ref:`traceCorrection`) and the later changes;
  a re-run of one Run 26 epoch with the correction agrees within 0.02 pix.
  The propagated imagePsf wasn't certified or used in the demonstration.
* **A test against arcs.** Run 26 has arcs (:doc:`psfMatchCalibs`).
  In the review, the arcs at the end of the run fell on the propagated maps
  to 0.03 pix in y in b and r and 0.08 pix in n,
  about half the scatter of the original reduction of the same arcs.
  That test belongs in :doc:`run26`.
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
* **Offset between lines and traces in r and m:** reduced by the trace correction
  to about ±0.01--0.02 pix in the corners (:doc:`quality`), but not removed.
* **Trace correction.** Neglects the slope of the trace,
  the variation of the PSF over its height, and the light of neighboring fibers;
  none quantified (:doc:`centroidBias`).
* **Blue arm.** Uses the red-arm kernel, assuming the change is common to the arms;
  supported by the 27 January arcs in one epoch (:doc:`psfMatchCalibs`),
  not tested elsewhere.
  The borrowed kernel isn't matched by reference visit or ``doWarp`` in the code;
  the provenance headers record what was used.
* **Conditions enforced only by the documentation** (:doc:`running`):
  psfMatch must not see the propagated calibs;
  a camera without a calib in our collection falls back to the production calibs without an error;
  a psfMatch job must not be re-run into its existing output collection.
  The certify scripts now refuse superseded datasets and select with ``--id``,
  and whether the trace correction was applied is recorded (``psfCorrected``).
* **Line rejection.** The fit rejects 9--28% of the good arc lines (most in r; :doc:`quality`),
  as outliers or as bad reference lines; which, and why so many, hasn't been examined.
* **Target-line scatter isn't checked.** The checks of ``psfMatchCalibs`` test the median offset
  of the target lines, not their scatter.
* **Reference sharpness.** The reference is used as the source whatever its focus
  (:ref:`psfMatchCalibsSharpness`).
* **imagePsf inputs.** Dense and sparse arcs are combined on the assumption that the
  hexapod moves between them were repeatable; the per-exposure focus measurement
  (PIPE2D-2064) could check this for Run 30.
* **Epochs.** Chosen from ``W_SHEXDT`` and local noon; the focus measurement (PIPE2D-2064)
  gives fewer and better epochs, and finds focus changes without a hexapod move.
* **Cost of the trace correction** in ``reduceExposure``: about 8 s per camera-visit
  (:doc:`running`); it could be computed once per epoch.
* **Sky-line reference wavelengths** have per-line errors (0.5--1.8 km/s rms in m and n)
  that could be corrected in the line list.
* **Per-fiber slit offsets** differ between Run 30 and Run 26 (0.3--1 km/s rms);
  fitting them to the Run 26 sky data would remove them.
* **b2:** the grid pattern in the quartz traces, and the nightly varying b soften.


Presentation
------------

* Color scales saturate in the n and b2 panels in :doc:`run26`,
  and the 128 pix bins of :numref:`figResidualsDx` and :numref:`figResidualsDy` hide the edge features.
