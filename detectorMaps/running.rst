Running the system
==================

This page gives the sequence of commands for making detectorMaps
and propagating them to data taken at a different focus,
using the Run 26 reprocessing as the example.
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

   psfMatch must not see ``$CALIBS``:
   for its target it needs the production ``detectorMap_calib``
   (from ``PFS/defaults``),
   and ``$CALIBS`` would shadow that with our own outputs.

.. PP: Explain why this is important. By "production detectorMap_calib", we mean a certified detectorMap that is pretty close to the truth, which we use to get the PSF-matching kernel.

Any camera without a calib certified in our collection
quietly falls back to the production calibs in ``PFS/defaults``,
so check the calib lookup before reducing.

.. PP: fitImagePsf comes before detectorMap because the detectorMap fit uses the PSF to correct the trace centroids. But fitImagePsf needs a detectorMap, so how do we get the first detectorMap? Presumably we run the detectorMap fit with the trace correction disabled (what's the config setting to change?)? This needs to be explained in the text.


1. Fit the imagePsf
-------------------

The detectorMap fit corrects the trace centroids using the imagePsf
(:ref:`the trace correction <traceCorrection>`),
so the imagePsf comes first.
It needs only an approximate detectorMap,
which is adjusted to each exposure using the arc lines;
we used an earlier fit of the Run 30 detectorMap, certified in ``$CALIBS30``
(without one, the production detectorMap in ``PFS/defaults`` is used).
Fit the imagePsf (est. 15--30 minutes; see :doc:`fitImagePsf` for the choice of visits)::

    pipetask --log-level pfs=INFO run --register-dataset-types -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/fitImagePsf.yaml' \
        -i $CALIBS30,drpActor/reductions,PFS/defaults \
        -o $PREFIX-imagePsf \
        -d "(visit IN (149263, 148322) AND arm = 'b') OR (visit IN (149263) AND arm = 'r') OR (visit IN (149881) AND arm = 'm') OR (visit IN (149263, 148313) AND arm = 'n')" \
        -j 50 --skip-existing-in drpActor/reductions

.. PP: Remove --register-dataset-types from all the pipetask commands.
.. PP: I think that the detectorMap we use at this stage doesn't need to be super-accurate, since Piff does its own centroiding. If that's right, it's worth stating.
.. PP: Need to include Xe arcs for n, to get lines at the blue end.

Check the PSF sizes (about 1.2--1.26 pix) and the numbers of candidates,
then certify the ``imagePsf_candidate`` from each RUN::

    certifyImagePsfs.py $REPO <RUN> $CALIBS30 --instrument PFS --begin-date 2026-08-24T00:00:00


2. Fit the detectorMaps
-----------------------

Fit the detectorMap from the Run 30 detectorMap sequence (est. 1--2 hours),
with ``$CALIBS30`` in the inputs so that the imagePsf is found.
The m arm uses its own visits, which keeps the b exposures of the m sequence out of the b fit::

    pipetask --log-level pfs=INFO run --register-dataset-types -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/detectorMap.yaml' \
        -i $CALIBS30,drpActor/reductions,PFS/defaults \
        -o $PREFIX-detectorMap \
        -d "(visit IN (148302..148332) AND arm IN ('b', 'r', 'n')) OR (visit IN (148334..148348) AND arm = 'm')" \
        -j 50 --skip-existing-in drpActor/reductions

.. PP: Note that the b exposures of the m sequence have a small shift relative to the b exposures of the r sequence, and so the two sets of b exposures are not consistent with each other and should not be used together to fit a single detectorMap.

(For Run 26, the n arm was run separately, from a fresh ISR collection,
to get cosmic-ray masking for n.)
Slit offsets and the detector correction are on by default in ``detectorMap.yaml``.
If no imagePsf is found, the traces are silently left uncorrected
(apart from a warning in the log),
so check the log for "Corrected trace centroids to the line frame using the PSF".
Check the fit statistics in the log
(see :doc:`quality`),
then certify the ``detectorMap_candidate`` from each RUN::

    certifyDetectorMaps.py $REPO <RUN> $CALIBS30 --instrument PFS --begin-date 2026-08-24T00:00:00

.. PP: Running n separately is a detail that shouldn't be mentioned here.

The certify scripts take everything in a RUN,
so a RUN must not contain superseded datasets (e.g., from a camera that was re-run);
they refuse to certify them.


3. Propagate the calibs
-----------------------

For each epoch, run psfMatchCalibs for r, m and n (est. 5 minutes per job),
and then for b with the kernel of the red arm.
For example, for epoch e08 (target 137866 for r, b and n; 137905 for m)::

    INPUTS=$CALIBS30,drpActor/reductions,PFS/defaults
    E=e08-20260114

    pipetask --log-level pfs=INFO run --register-dataset-types -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/psfMatchCalibs.yaml' \
        -i $INPUTS -o $PREFIX-psfMatch/$E/r \
        -d "visit IN (137866, 148258) AND arm = 'r'" \
        -c parameters:referenceIsLater=True --skip-existing-in drpActor/reductions

    pipetask ... -i $INPUTS -o $PREFIX-psfMatch/$E/m \
        -d "visit IN (137905, 150780) AND arm = 'm'" \
        -c parameters:referenceIsLater=True

    pipetask ... -i $INPUTS -o $PREFIX-psfMatch/$E/n \
        -d "visit IN (137866, 148258) AND arm = 'n'" \
        -c parameters:referenceIsLater=True

    # After r has succeeded:
    pipetask ... -i $PREFIX-psfMatch/$E/r,$INPUTS -o $PREFIX-psfMatch/$E/b \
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
from the job's RUN (not its chain: the b chain includes the r collection,
so certifying from the chain would certify r twice)::

    certifyDetectorMaps.py $REPO <RUN> $CALIBS --instrument PFS \
        --datasetType detectorMap_candidate --begin-date <BEGIN> --end-date <END>
    certifyFiberProfiles.py $REPO <RUN> $CALIBS --instrument PFS \
        --datasetType fiberProfiles_candidate --begin-date <BEGIN> --end-date <END>
    certifyImagePsfs.py $REPO <RUN> $CALIBS --instrument PFS \
        --datasetType imagePsf_candidate --begin-date <BEGIN> --end-date <END>

.. PP: Are you sure about certifying from the chain would certify r twice? The r results are in the chain only once, right? Please double check this. If it's true, explain in some more detail.

All three must be certified:
the per-exposure adjustment in the reductions corrects the traces
with the imagePsf for the exposure's focus (the convolved PSF from ``psfMatchCalibs``).

An overlapping certification (e.g., from an earlier run) must first be removed
with ``butlerDecertify.py``.


4. Reduce
---------

Check that every (visit, camera) to be reduced finds its calibs
(detectorMap, fiberProfiles and imagePsf) in ``$CALIBS``,
then reduce as usual, with the propagated calibs first in the inputs::

    pipetask --log-level pfs=INFO run --register-dataset-types -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/reduceExposure.yaml#cosmicray,reduceExposure' \
        -i $CALIBS,drpActor/reductions,PFS/defaults -o $PREFIX \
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
