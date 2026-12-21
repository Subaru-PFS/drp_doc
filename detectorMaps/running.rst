Running the system
==================

This page gives the sequence of commands for making detectorMaps
and propagating them to data taken at a different focus,
using the Run 26 reprocessing as the example.
It is written for the pipeline team reprocessing a run
(mostly runs up to Run 28, before the hexapod was fixed; see :doc:`introduction`),
not for routine processing.
Run 26 was reprocessed with calibrations made in Run 30.
Run 30 was the first run with sparse ("shaka") arcs,
which are needed to measure the imagePsf (:doc:`fitImagePsf`),
and so to use ``psfMatchCalibs``.
It was also after the hexapod was fixed, so the instrument was stable,
and it was the most recent run for most of this work.

The commands below are those used for Run 26, slightly simplified,
updated for the correction of the trace centroids using the imagePsf
(:ref:`the trace correction <traceCorrection>`),
which was added after the Run 26 demonstration (:doc:`run26`).

Setup::

    source ~/stacks/current/loadLSST.bash
    setup pfs_pipe2d
    setup -jr /path/to/datamodel   # with PIPE2D-1823
    setup -jr /path/to/obs_pfs   # with PIPE2D-1823
    setup -jr /path/to/drp_stella   # with PIPE2D-1823

    REPO=/work/datastore
    PREFIX=u/price/pipe2d-1823/20261116
    CALIBS30=$PREFIX-calibs30    # certified Run 30 detectorMap, imagePsf
    CALIBS=$PREFIX-calibs        # certified propagated calibs for Run 26

The collections and their roles:

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Collection
     - Contents
   * - ``$CALIBS30``
     - Certified Run 30 detectorMap and imagePsf: inputs to the detectorMap fit and psfMatch
   * - ``$CALIBS``
     - Certified propagated calibs (psfMatch outputs: detectorMap, fiberProfiles and imagePsf):
       inputs to the reductions
   * - ``$PREFIX-detectorMap``
     - Run 30 detectorMap fit
   * - ``$PREFIX-imagePsf``
     - Run 30 imagePsf fit
   * - ``$PREFIX-psfMatch/<epoch>/<arm>``
     - psfMatchCalibs, one per epoch and arm
   * - ``$PREFIX``
     - Reductions

.. warning::

   psfMatch must not see ``$CALIBS``.
   It warps the target onto the reference using the target's calib detectorMap,
   and the kernel measures the change relative to that detectorMap
   (see :doc:`psfMatchCalibs`).
   So the target's calib detectorMap must be pretty close to the truth at the target's focus,
   so that the remaining change is small enough for the kernel to represent:
   for Run 26, this is the production ``detectorMap_calib`` (from ``PFS/defaults``),
   which was certified for that data.
   ``$CALIBS`` would shadow that with our own outputs
   (e.g., from an earlier psfMatch run),
   making the result depend on what was run before.

Any camera without a calib certified in our collection
quietly falls back to the production calibs in ``PFS/defaults``,
so check the calib lookup before reducing.

Fit the imagePsf
-------------------

The detectorMap fit corrects the trace centroids using the imagePsf
(:ref:`the trace correction <traceCorrection>`),
so the imagePsf comes first.
But fitting the imagePsf needs a detectorMap.
It doesn't need to be very accurate:
it is used to find the lines and to mask the neighboring fibers,
the candidates are centroided on the image,
and Piff fits the center of each candidate itself.
The detectorMap is also adjusted to each exposure using the arc lines alone,
with the trace correction disabled
(``reduceExposure:centroidTraces.doCorrectPsf=False`` in ``fitImagePsf.yaml``),
so no imagePsf is needed.
So an existing detectorMap is good enough:
we used an earlier fit of the Run 30 detectorMap, certified in ``$CALIBS30``;
without one, the production detectorMap in ``PFS/defaults`` is used.
If no existing detectorMap is close enough
(e.g., after a change to the instrument),
first fit a detectorMap as in step 2 with the trace correction disabled
(``-c measureCentroids:centroidTraces.doCorrectPsf=False``),
and certify it in ``$CALIBS30``.

Fit the imagePsf (est. 15--30 minutes; see :doc:`fitImagePsf` for the choice of visits)::

    pipetask --log-level pfs=INFO run -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/fitImagePsf.yaml' \
        -i $CALIBS30,PFS/defaults \
        -o $PREFIX-imagePsf \
        -d "(visit IN (149263, 148322) AND arm = 'b')
            OR (visit IN (149263) AND arm = 'r')
            OR (visit IN (149881) AND arm = 'm')
            OR (visit IN (149263, 148313, 148316) AND arm = 'n')" \
        -j 50

For n, the dense Xe arc (148316) provides lines at the blue end;
it wasn't included in the Run 30 fit.

Check the PSF sizes (about 1.2--1.26 pix) and the numbers of candidates,
then certify the ``imagePsf_candidate`` from each RUN::

    certifyImagePsfs.py $REPO <RUN> $CALIBS30 --instrument PFS --begin-date 2026-08-24T00:00:00


Fit the detectorMaps
-----------------------

Fit the detectorMap from the Run 30 detectorMap sequence (est. 1--2 hours),
with ``$CALIBS30`` in the inputs so that the imagePsf is found.
The m arm uses its own visits.
The b exposures of the m sequence have a small shift relative to those of the r sequence,
so the two sets of b exposures are not consistent with each other,
and must not be used together to fit a single detectorMap;
the data query keeps the b exposures of the m sequence out of the b fit::

    pipetask --log-level pfs=INFO run -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/detectorMap.yaml' \
        -i $CALIBS30,PFS/defaults \
        -o $PREFIX-detectorMap \
        -d "(visit IN (148302..148332) AND arm IN ('b', 'r', 'n'))
            OR (visit IN (148334..148348) AND arm = 'm')" \
        -j 50

Slit offsets and the detector correction are on by default in ``detectorMap.yaml``.
If no imagePsf is found, the traces are silently left uncorrected
(apart from a warning in the log),
so check the log for "Corrected trace centroids to the line frame using the PSF".
Check the fit statistics in the log
(see :doc:`quality`),
then certify the ``detectorMap_candidate`` from each RUN::

    certifyDetectorMaps.py $REPO <RUN> $CALIBS30 --instrument PFS --begin-date 2026-08-24T00:00:00

The certify scripts take everything in a RUN,
so a RUN must not contain superseded datasets (e.g., from a camera that was re-run);
they refuse to certify them.


Propagate the calibs
-----------------------

For each epoch, run psfMatchCalibs for r, m and n (est. 5 minutes per job),
and then for b with the kernel of the red arm.
For example, for epoch e08 (target 137866 for r, b and n; 137905 for m)::

    INPUTS=$CALIBS30,PFS/defaults
    PIPELINE='$DRP_STELLA_DIR/pipelines/psfMatchCalibs.yaml'
    E=e08-20260114

    pipetask --log-level pfs=INFO run -b $REPO -p $PIPELINE \
        -i $INPUTS -o $PREFIX-psfMatch/$E/r \
        -d "visit IN (137866, 148258) AND arm = 'r'" \
        -c parameters:referenceIsLater=True

    pipetask --log-level pfs=INFO run -b $REPO -p $PIPELINE \
        -i $INPUTS -o $PREFIX-psfMatch/$E/m \
        -d "visit IN (137905, 150780) AND arm = 'm'" \
        -c parameters:referenceIsLater=True

    pipetask --log-level pfs=INFO run -b $REPO -p $PIPELINE \
        -i $INPUTS -o $PREFIX-psfMatch/$E/n \
        -d "visit IN (137866, 148258) AND arm = 'n'" \
        -c parameters:referenceIsLater=True

    # After r has succeeded:
    pipetask --log-level pfs=INFO run -b $REPO -p $PIPELINE \
        -i $PREFIX-psfMatch/$E/r,$INPUTS -o $PREFIX-psfMatch/$E/b \
        -d "visit IN (137866, 148258) AND arm = 'b'" \
        -c parameters:referenceIsLater=True -c psfMatchCalibs:kernelArm=r

Jobs for different epochs are independent and can run in parallel
(each job has only about 4 psfMatchCalibs quanta).

.. warning::

   To re-run a psfMatch job, first remove its runs and collections
   (``butler remove-runs``, ``butler remove-collections``).
   Don't re-run into an existing output collection:
   pipetask builds the graph from the output chain as it stands
   (``--rebase`` doesn't change that),
   so a re-run b job would not see a new r kernel
   (it fails, or silently uses the old one).

Check the results (see :doc:`psfMatchCalibs`),
then certify the outputs of each job for the validity range of the epochs it covers,
from the job's output collection, selecting the job's arm with ``--id``.
For the b job (and likewise for r, m and n)::

    certifyDetectorMaps.py $REPO $PREFIX-psfMatch/$E/b $CALIBS --instrument PFS --id arm=b \
        --datasetType detectorMap_candidate --begin-date <BEGIN> --end-date <END>
    certifyFiberProfiles.py $REPO $PREFIX-psfMatch/$E/b $CALIBS --instrument PFS --id arm=b \
        --datasetType fiberProfiles_candidate --begin-date <BEGIN> --end-date <END>
    certifyImagePsfs.py $REPO $PREFIX-psfMatch/$E/b $CALIBS --instrument PFS --id arm=b \
        --datasetType imagePsf_candidate --begin-date <BEGIN> --end-date <END>

Without ``--id``, the certify scripts certify every candidate in the collection they are given.
The b job has the r job's output in its inputs (for the r kernel),
so the b output chain includes the r job's RUN.
Without ``--id arm=b``, certifying from the b chain would try to certify the r candidates again
(as new copies), which fails with a conflict with their existing certification;
the whole certification is rolled back, so the b candidates aren't certified either.

All three must be certified:
the per-exposure adjustment in the reductions corrects the traces
with the imagePsf for the exposure's focus (the convolved PSF from ``psfMatchCalibs``).

An overlapping certification (e.g., from an earlier run) must first be removed
with ``butlerDecertify.py``.


Reduce
---------

Check that every (visit, camera) to be reduced finds its calibs
(detectorMap, fiberProfiles and imagePsf) in ``$CALIBS``,
then reduce as usual, with the propagated calibs first in the inputs::

    pipetask --log-level pfs=INFO run -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/reduceExposure.yaml#cosmicray,reduceExposure' \
        -i $CALIBS,PFS/defaults -o $PREFIX \
        -d "visit IN (...)" \
        -c reduceExposure:doApplyFiberNorms=False -c reduceExposure:doApplySkyNorms=False

The fiberNorms and skyNorms were turned off for the Run 26 validation.
The production Run 26 fiberNorms were made with the production fiberProfiles,
so they don't match the propagated profiles
(and may change within the run, which would add jumps to the quartz-flux test);
and re-measuring them from the Run 26 quartzes would make the quartz-flux test circular.
Without fiberNorms, ``pfsMerged`` isn't useful, so ``mergeArms`` wasn't run.
Whether the fiberNorms need to be re-measured with the propagated calibrations
remains to be determined.


Cost
----

The times below are summed over the quanta of each step,
from the task logs of the December runs on the server
(each quantum runs in one process; the times are its elapsed time while running under ``-j 50``).
The trace correction was timed on a laptop.

.. list-table::
   :header-rows: 1
   :widths: 25 20 55

   * - Step
     - Summed time
     - Notes
   * - Fit the detectorMaps (all 16 cameras)
     - About 9 hours
     - ``measureCentroids`` 5 hours (about 40 s per camera-visit);
       ``fitDetectorMap`` 4 hours (8--20 minutes per camera)
   * - ``psfMatchCalibs`` (one epoch, all 16 cameras)
     - About 1.5 hours
     - 4 (b) to 9 (n) minutes per camera;
       16 epochs for Run 26 is about 24 hours
   * - Trace correction in ``reduceExposure``
     - About 8 s per camera-visit
     - Almost all in building the correction grid from the PSF;
       for Run 26 (7700 camera-visits) about 17 hours

How far parallel processing (``-j``) reduces the wall time depends on the number of quanta:

* **detectorMap fit:** ``measureCentroids`` has one quantum per camera-visit
  (432 for Run 30), so it divides among the processes (about 6 minutes with ``-j 50``);
  ``fitDetectorMap`` has only one quantum per camera,
  so no more than 16 processes help, and the wall time is at least that of the slowest camera
  (about 20 minutes, r).
  The fit therefore takes about 30 minutes with ``-j 16`` or more,
  but about 9 hours in one process.
* **psfMatchCalibs:** one quantum per camera, 4 per job,
  and the b job has to wait for the r job.
  An epoch takes about 10 minutes (r then b, with n taking as long) given 8 or more processes;
  the epochs are independent,
  so all 16 Run 26 epochs (64 quanta) take about 10--20 minutes given 64 processes,
  or about 24 hours in one.
* **Trace correction:** it adds to each ``reduceExposure`` quantum (one per camera-visit),
  so it divides among the processes like the rest of the reduction:
  about 20 minutes of wall time for Run 26 with ``-j 50``.

Running many processes at once may slow each one (memory and I/O),
which the summed times include for ``-j 50`` but which hasn't been measured separately.
The correction grid depends only on the PSF and the trace positions,
so it could be computed once per epoch rather than per exposure.
