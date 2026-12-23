Building the reference calibrations
===================================

The reference run needs a certified imagePsf, detectorMap and fiberProfiles,
made in that order:
the detectorMap fit uses the imagePsf to correct the traces,
and the fiberProfiles are measured about the traces that the detectorMap places.


Inputs
------

From the reference run:

* the **detectorMap sequence**: arcs of all the lamps (Ar, Ne, Kr, Xe, HgCd, He) and quartzes.
  The m arm has its own sequence;
  the b exposures of the m sequence are shifted slightly relative to those of the r sequence,
  and must be kept out of the b fit;
* a **shaka Ne arc** for each arm (e.g., pfsConfig design ``cobraHome-MOD4_group2``);
* a **dense HgCd arc** for b, since Ne has no strong lines at the blue end of b;
* **dense Ar and Xe arcs** for n, since Ne has few lines beyond about 1047 nm
  and few at the blue end.

(Shaka HgCd, Ar and Xe arcs would be preferred instead of the dense arcs,
but not currently available as of Run 31.)

The imagePsf fit combines exposures from either side of the fiberProfiles sequences
(Run 30's dense arcs come from before them, and its shaka arcs from after),
which assumes that the hexapod returns to the same focus.
That holds from Run 29 on.

.. list-table:: Run 30 inputs.
   :header-rows: 1
   :widths: 25 75

   * - Purpose
     - Visits
   * - detectorMap (b, r, n)
     - 148302..148332
   * - detectorMap (m)
     - 148334..148348
   * - imagePsf (b)
     - 149263 (shaka Ne), 148322 (HgCd)
   * - imagePsf (r)
     - 149263 (shaka Ne)
   * - imagePsf (m)
     - 149881 (shaka Ne)
   * - imagePsf (n)
     - 149263 (shaka Ne), 148313 (Ar), 148316 (Xe)

Setup (with placeholders for the collections)::

    source ~/stacks/current/loadLSST.bash
    setup pfs_pipe2d

    REPO=/path/to/repo
    CALIBS_REF=<collection for the certified reference imagePsf and detectorMap>
    OUT=<prefix for output collections>
    BEGIN=<start of the reference run's validity, e.g., 2026-08-24T00:00:00>

In our example, the reference calibrations will be certified with no end date,
and the validity ranges will begin at midnight UTC (which is the middle of the day in Hawaii).


Fit the imagePsf
----------------

The imagePsf fit needs a detectorMap, to find the lines and mask the neighboring fibers,
but not an accurate one:
it is adjusted to each exposure using the arc lines,
and the fit doesn't use traces.
The reference run's existing certified detectorMap, or the production detectorMap, is good enough.
If neither is within a few pixels (e.g., after a change to the instrument),
first fit a detectorMap as below with ``-c measureCentroids:centroidTraces.doCorrectPsf=False``,
and certify it in ``$CALIBS_REF``;
decertify it (``butlerDecertify.py``) before certifying the final detectorMap.

The fit takes 15--30 minutes::

    pipetask --log-level pfs=INFO run -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/fitImagePsf.yaml' \
        -i $CALIBS_REF,PFS/defaults \
        -o $OUT-imagePsf \
        -d "(visit IN (149263, 148322) AND arm = 'b')
            OR (visit IN (149263) AND arm = 'r')
            OR (visit IN (149881) AND arm = 'm')
            OR (visit IN (149263, 148313, 148316) AND arm = 'n')" \
        -j 16

The pipeline includes ``fitImagePsfQa``, which writes the QA plots;
adding ``#fit`` to the pipeline omits it.
Check the results (:ref:`checksImagePsf`),
then certify the ``imagePsf_candidate`` from the job's RUN (the one under ``$OUT-imagePsf``)::

    certifyImagePsfs.py $REPO <RUN> $CALIBS_REF --instrument PFS --begin-date $BEGIN


Fit the detectorMap
-------------------

The detectorMap fit pipeline takes about 30 minutes with ``-j 16`` or more
(one quantum per camera)::

    pipetask --log-level pfs=INFO run -b $REPO \
        -p '$DRP_STELLA_DIR/pipelines/detectorMap.yaml' \
        -i $CALIBS_REF,PFS/defaults \
        -o $OUT-detectorMap \
        -d "(visit IN (148302..148332) AND arm IN ('b', 'r', 'n'))
            OR (visit IN (148334..148348) AND arm = 'm')" \
        -j 16

``detectorMap.yaml`` fits the per-fiber slit offsets and the detector correction by default;
both use the quartzes of the detectorMap sequence.
Check the results (:ref:`checksDetectorMap`),
then certify the ``detectorMap_candidate`` from the job's RUN::

    certifyDetectorMaps.py $REPO <RUN> $CALIBS_REF --instrument PFS --begin-date $BEGIN

The certify scripts refuse a collection that holds superseded datasets
(e.g., an output chain in which a camera was re-run);
certify from the RUNs that hold only the datasets you want.


Re-measure the fiberProfiles
----------------------------

Re-measure the reference run's fiberProfiles with the new detectorMap where possible,
since it defines the positions of the traces about which the profiles are measured.
Run the usual fiberProfiles production with ``$CALIBS_REF`` first in the inputs,
so that it uses the new detectorMap and imagePsf,
and certify the result in ``$CALIBS_REF``.
Otherwise, the existing fiberProfiles of the reference run are used.
