Propagating to each epoch
=========================

For each epoch of the run being reprocessed,
``psfMatchCalibs`` measures the change in the PSF between a reference exposure and a target exposure,
and applies it to the reference calibrations,
writing a detectorMap, fiberProfiles and imagePsf for the epoch.
This page describes how to choose the epochs and exposures, run the jobs, certify the results,
and check that the reductions will find them.


Identify the epochs
-------------------

An epoch is a period of constant focus;
each gets one set of calibrations.
The focus is constant between hexapod moves, and changes in steps,
but not every move changes it,
and it can change without a move.

* **Best:** measure the focus of every exposure, and put the epoch boundaries where it changes.
  A change of focus changes the spatial scale of the spectrum,
  which the QA team measures for each camera-visit as ``stretchX``
  (``dmLineResiduals`` in ``drp_qa``; PIPE2D-2064).
  Put the boundaries where it steps.
  :numref:`figFocusRun26` shows the focus through Run 26.

* **Otherwise:** split at hexapod moves.
  The raw header keyword ``W_SHEXDT`` is the MJD of the last hexapod move:
  exposures with the same value were taken without a move in between.
  Treat moves in different spectrographs within an hour of each other as one.
  This gives more epochs than necessary (for Run 26, 24 against the 4--11 per spectrograph
  that the focus measurement shows),
  which costs time but not accuracy,
  and it misses changes without a move
  (Run 26 has one, in SM1 on 8 January).

The epochs are common to all four spectrographs, which share the jobs.

**Validity ranges.**
Each epoch's validity range must cover all of its exposures and none of its neighbors',
so a boundary can go anywhere between the last exposure before a change and the first after it.
Put it at midnight UTC (the middle of the day in Hawaii) when that falls in the gap,
as it does for a change made during the day;
otherwise, at the time of the change (e.g., the ``W_SHEXDT`` of the move).
The certify scripts take full ISO-8601 times for ``--begin-date`` and ``--end-date``.
The first epoch begins and the last ends at the start and end of the run.

.. _figFocusRun26:

.. figure:: figures/focusRun26.png
   :width: 85%

   Slit focus against time for each spectrograph in Run 26,
   measured on every exposure from the b (blue) and r (orange) arms.
   Dots are sky exposures, open squares quartzes, and stars Ne arcs.
   The grey lines are the boundaries of the 24 epochs used;
   about half of them separate epochs with the same focus.
   The constant b--r offset in each spectrograph is an uncertainty in the zero point.


Choose the exposures
--------------------

**Reference.**
One exposure from the reference run for each arm that measures a kernel (r, m and n),
at the focus of the reference calibrations.
It must have the same kind of emission lines as the targets:
a sky exposure for sky targets, or an arc of the same lamp for arc targets.
For sky, prefer an "all sky" exposure (fibers on blank sky), which maximizes the uncontaminated fibers.
For Run 30: 148258 (all sky, 900 s) for r, b and n;
150780 (science, 450 s) for m, which has no all-sky exposure;
and, from the detectorMap sequences, Ne 148324 (b, r and n), Ne 148338 (m) and Ar 148313 for arc targets.

**Targets.**
For each epoch, one target for r and one for m,
where the epoch has suitable exposures in that arm:

* Sky targets are science exposures without lamps, of at least 100 s,
  excluding engineering exposures (focus sweeps, raster scans)
  and exposures on the fibers-at-home design.
  Prefer, in order: those with the most spectrographs;
  the program (SSP_CO, SSP_GE, others, then SSP_GA);
  and the longest exposure.

  The run logs give the program, lamps, design and purpose of each exposure.
* An arc makes a better target than sky (more lines, little continuum, no variability),
  if its lamp has enough lines in the arm:
  Ne for r, m (and so b), and Ar for n.
  In Run 26, a Ne target predicted the lines of the other lamps to 0.003 pix in x
  and 0.02--0.03 pix in y in b and r.
  Ne is a poor target for n (y soften 0.078 pix, against 0.058 pix for a sky target).
  Most early runs don't have arcs in every epoch.
* For each camera, an epoch without a suitable target
  (including a target that lacks that spectrograph) borrows the calibrations
  of the nearest epoch in time that has one,
  so that the validity ranges are contiguous and don't overlap.

**Arms.**
r, m and n each measure their own kernel.
For n, Run 26 used the sky target and reference of the epoch's primary red arm
(r if the epoch has an r target, otherwise m);
where r has a Ne arc target, give n a sky or Ar target instead.
b has too few sky lines to measure a kernel,
so it uses the kernel of the primary red arm,
with the same target and reference.


Run the jobs
------------

.. warning::

   The inputs to ``psfMatchCalibs`` must not include the propagated calibrations (``$CALIBS`` below).
   The target is warped using its calib detectorMap,
   which must be the one certified for the target's data originally
   (the production calibration, in ``PFS/defaults``),
   so that the remaining change is small enough for the kernel to represent.

Setup, following :doc:`building`::

    CALIBS=<collection for the certified propagated calibrations>
    INPUTS=$CALIBS_REF,PFS/defaults
    PIPELINE='$DRP_STELLA_DIR/pipelines/psfMatchCalibs.yaml'

Each job processes two visits (the target and the reference) for one arm.
``referenceIsLater=True`` says that the reference is the later visit,
as it always is when reprocessing an earlier run.
Run r, m and n, then b with the r job's output added to the inputs.
For example, for epoch e08 of Run 26 (target 137866 for r, b and n; 137905 for m)::

    E=e08

    pipetask --log-level pfs=INFO run -b $REPO -p $PIPELINE \
        -i $INPUTS -o $OUT-psfMatch/$E/r \
        -d "visit IN (137866, 148258) AND arm = 'r'" \
        -c parameters:referenceIsLater=True

    pipetask --log-level pfs=INFO run -b $REPO -p $PIPELINE \
        -i $INPUTS -o $OUT-psfMatch/$E/m \
        -d "visit IN (137905, 150780) AND arm = 'm'" \
        -c parameters:referenceIsLater=True

    pipetask --log-level pfs=INFO run -b $REPO -p $PIPELINE \
        -i $INPUTS -o $OUT-psfMatch/$E/n \
        -d "visit IN (137866, 148258) AND arm = 'n'" \
        -c parameters:referenceIsLater=True

    # After r has succeeded:
    pipetask --log-level pfs=INFO run -b $REPO -p $PIPELINE \
        -i $OUT-psfMatch/$E/r,$INPUTS -o $OUT-psfMatch/$E/b \
        -d "visit IN (137866, 148258) AND arm = 'b'" \
        -c parameters:referenceIsLater=True -c psfMatchCalibs:kernelArm=r

For an epoch whose primary red arm is m, use the m target and reference for n and b,
and ``kernelArm=m``.
Each job has one quantum per spectrograph, taking 4--9 minutes each;
add ``-j 4`` to run them in parallel, so that an epoch takes about 10--15 minutes (r, then b).
Epochs are independent and can run in parallel.

.. warning::

   To re-run a job, first remove its output runs and collection
   (``butler remove-runs``, ``butler remove-collections``).
   A job re-run into an existing output collection builds its graph from the old chain,
   so a re-run b job may silently use the old r kernel.

Check each job (:ref:`checksPsfMatch`) before certifying it.


Certify
-------

Certify all three outputs of each job for the validity range of its epoch,
or of all the epochs that borrow its calibrations,
selecting the job's arm with ``--id``
(the b job's output chain includes the r job's outputs, which would otherwise be certified again).
For the b job of an epoch (and likewise for r, m and n)::

    ARGS="$REPO $OUT-psfMatch/$E/b $CALIBS --instrument PFS --id arm=b --begin-date <BEGIN> --end-date <END>"
    certifyDetectorMaps.py $ARGS
    certifyFiberProfiles.py $ARGS --datasetType fiberProfiles_candidate
    certifyImagePsfs.py $ARGS

Choose the dates as described under *Validity ranges*, above.
An overlapping certification (e.g., from an earlier attempt) must first be removed
with ``butlerDecertify.py``.


Check the calibration lookup
----------------------------

A camera without a calibration in ``$CALIBS`` for an exposure
quietly falls back to the production calibration in ``PFS/defaults``.
Before reducing, check what every exposure will get, with ``checkCalibLookup.py`` (in ``drp_stella``)::

    checkCalibLookup.py $REPO -i $CALIBS,PFS/defaults -d "visit IN (...)" \
        --datasetTypes detectorMap_calib fiberProfiles imagePsf \
        --expect $CALIBS --same-run --csv lookup.csv

This looks up each calibration for every (visit, camera) as the pipeline would,
reports the collection and RUN providing it,
and lists every one that is missing, ambiguous (the visit straddles two validity ranges),
from a collection other than those given by ``--expect``,
or (with ``--same-run``) not from the same psfMatch job as the others for that (visit, camera).
It exits with status 1 if there are any problems.
Add ``fiberNorms_calib`` if you certified fiberNorms in ``$CALIBS`` (below).
Without ``--datasetTypes`` (and ``--expect``),
it checks every calibration that ``reduceExposure`` requires in its default configuration,
wherever they come from.
Use the CSV file to check that each visit gets the calibrations of the epoch you intended.


Reduce
------

**fiberNorms.**
The production fiberNorms were made with the production fiberProfiles,
so they don't match the propagated fiberProfiles.
Where an epoch has quartz exposures,
measure fresh fiberNorms with the usual fiberNorms production,
with ``$CALIBS`` first in the inputs,
and certify them in ``$CALIBS`` for the epoch.
Where it hasn't, reduce without fiberNorms (``-c reduceExposure:doApplyFiberNorms=False``).
The Run 26 demonstration, reduced without fiberNorms, suggests that this is acceptable,
but fresh fiberNorms are better where they can be made.

Reduce as usual, with the propagated calibrations first in the inputs::

    pipetask --log-level pfs=INFO run -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/reduceExposure.yaml' \
        -i $CALIBS,PFS/defaults -o $OUT-reduce \
        -d "visit IN (...)"

Every exposure needs a certified imagePsf
(the propagated imagePsf, for the exposures covered here);
see the warning in :doc:`introduction`.
The trace correction adds about 8 s per camera-visit.
