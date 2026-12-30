.. _thetaphi:

Fiber throughput across the patrol region
=========================================

A fiber's throughput depends on where its cobra puts it.
As a cobra moves, its fiber bends and twists, and the light falling on the fiber's face changes;
relative to its value with the cobra at home,
a fiber's throughput varies smoothly by about 1% rms over its patrol region,
and on top of that each fiber has its own fine structure of about 0.2%.

The fiber normalizations (``fiberNorms``) are measured with the cobras at home,
so every spectrum taken with a cobra anywhere else needs a correction.
This chapter describes:

* the smooth model of each fiber's throughput as a function of the cobra's angles (:ref:`thetaphi-smooth`);
* each fiber's fine structure, a layer on top of it (:ref:`thetaphi-fine`);
* how the corrections get into the spectra, and how to make, read and change them
  (:ref:`thetaphi-into-spectra`, :ref:`thetaphi-running`).

The corrections replace ``skyNorms_calib`` entirely,
and the edge-vignetting and per-fiber terms of ``PfiCorrectionTask``.
They are not yet applied by default (:ref:`thetaphi-running`).


Conventions
-----------

**The reference.**
The throughput of a fiber is defined relative to its throughput with the cobra at home,
looking at the screen, with the instrument rotator at 0:
that is where the ``fiberNorms`` are measured.
We need to know how it varies over the patrol region, on the sky,
but there is no separate model of the screen:
only the product of the screen and the fiber matters.

**Angles.**
Cobra angles are in degrees, measured from the counter-clockwise hard stops,
as in the cobra calibration, the FPS and the ``pfsConfig``:
:math:`\theta` from ``tht0`` and :math:`\phi` from ``phiIn``.
Home, the clockwise :math:`\theta` stop, is at :math:`360 + (\mathrm{tht1} - \mathrm{tht0}) \bmod 360`,
i.e. at 360–400°, and :math:`\phi = 0`.
:math:`\theta` and :math:`\theta + 360°` put the fiber in the same place.

**Factors and deviations.**
The corrections are multiplicative:
each is a factor by which the norm of a spectrum is multiplied (1 means no correction).
The models are written as deviations (the factor minus 1), as fractions.

**cobraHome.**
A cobraHome exposure has both arms driven to their hard stops.
In that state the fiber's throughput is not the smooth surface's value at home:
it differs from it by a per-fiber offset, :math:`\delta`
(about 0.2% rms over the fibers),
and the fiber sits 60–70 µm off where its angles would put it.
So a cobraHome exposure is recognised by what the FPS did,
not by the angles in the ``pfsConfig``:
its ``cobraCommand`` is ``HOME_BOTH``
(`DAMD-200 <https://pfs-jira.naoj.org/jira/browse/DAMD-200>`_);
for older ``pfsConfig`` files, whose ``HOME`` doesn't say which arm went home,
it is ``HOME`` with :math:`\theta` at its home angle and :math:`\phi = 0`
(within ``thetaPhiCorrection.homeTolerance``, 0.5°).
A ``pfsConfig`` written before DAMD_VER 6 has no ``cobraCommand`` (it is ``NOT_SET``),
so for those only the angles are used.


Products
--------

.. list-table::
   :header-rows: 1
   :widths: 20 12 20 48

   * - Dataset
     - Status
     - Class
     - Contents
   * - ``thetaPhiModel_calib``
     - Current (input)
     - :py:class:`~pfs.datamodel.PfsThetaPhiModel`
     - The smooth model of every fiber's throughput against the cobra angles,
       with :math:`\alpha` for each arm (:ref:`thetaphi-smooth`).
       One file for the whole PFI;
       a calibration, read by ``reduceExposure``. [#format]_
   * - ``thetaPhiHome_calib``
     - Current (input)
     - :py:class:`~pfs.datamodel.PfsThetaPhiHome`
     - Each fiber's cobraHome offset :math:`\delta` for one run (:ref:`thetaphi-smooth`),
       measured against one smooth model;
       a calibration, read by ``reduceExposure``. [#format]_
   * - ``thetaPhiFine_calib``
     - Current (input)
     - :py:class:`~pfs.datamodel.PfsThetaPhiFine`
     - Each fiber's fine structure, for one arm (:ref:`thetaphi-fine`);
       a calibration, read by ``reduceExposure``. [#format]_
   * - ``thetaPhiFineQa``
     - QA [#qa]_
     - :py:class:`~pfs.datamodel.ThetaPhiFineQa`
     - The training data of a fine layer, and its leave-one-night-out predictions (:ref:`thetaphi-fineqa`).
   * - ``skyNorms``
     - Current
     - ``ConstantPerFiber``
     - Each fiber's throughput measured from the sky in one visit, relative to the ``fiberNorms`` alone:
       the raw data for testing and updating these models.
   * - ``skyNorms_calib``
     - Deprecated [#deprecated]_
     - ``ConstantPerFiber``
     - A combination of skyNorms; replaced by the calibrations above.

.. [#format] Described in the datamodel (``datamodel.txt``,
   "Fiber throughput across the patrol region").
.. [#qa] Only needed for QA: nothing in the pipeline reads it.
.. [#deprecated] An early attempt to measure the fibers' throughput on the sky,
   applied whatever the cobras' positions; no longer applied.

The calibrations are inputs: you don't need to read them to use the spectra.
``reduceExposure`` looks them up and applies them,
and records in each ``pfsArm`` what it applied (:ref:`thetaphi-into-spectra`).


.. _thetaphi-into-spectra:

How the corrections get into the spectra
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

For each fiber of an exposure, ``reduceExposure`` reads the cobra's angles
and ``cobraCommand`` from the ``pfsConfig``, and multiplies the fiber's norm by

.. math::

   \mathrm{corrThetaPhi} \times \mathrm{corrFine} =
   \frac{1 + \alpha_\mathrm{arm}\, s(\theta, \phi)}{1 + \delta_\mathrm{run}} \times \bigl(1 + f(\theta, \phi)\bigr)

where :math:`s` is the smooth model, :math:`\delta_\mathrm{run}` the cobraHome offset for the exposure's run,
:math:`\alpha_\mathrm{arm}` the share of :math:`s` that the sky sees, and :math:`f` the fine layer.
For a cobraHome exposure both factors are 1, as the ``fiberNorms`` were measured in that state.
A fiber whose factor can't be calculated
(no usable smooth model, no :math:`\delta`, or no angles, as for a broken cobra)
gets a factor of 1 and keeps the other terms of the PFI correction;
the number of such fibers is recorded in the ``thetaPhiCorrection`` task metadata (``numNoCorrection``).
A fiber with no fine layer gets only the smooth one.
The m arm uses the r arm's :math:`\alpha` (``thetaPhiCorrection.armAlias``);
an arm with no :math:`\alpha` at all is not corrected (with a warning).
Only r has a fine layer so far (:ref:`thetaphi-fine`).

A spectrum of the sky (any exposure that isn't of a lamp) is also multiplied by

.. math::

   \mathrm{corrSky} = 1 + \sum_k \gamma_k T_{i_k}(x/R)\,T_{j_k}(y/R),

where :math:`x, y` is the fiber's position on the PFI (mm, from the ``pfsConfig``'s ``pfiCenter``),
:math:`T_n` are the Chebyshev polynomials, :math:`R` is a scale radius (250 mm by default),
and the coefficients :math:`\gamma_k` (per arm, stored with :math:`\alpha` in the smooth model)
run over total order :math:`i + j` from 1 to the model's ``gammaOrder``.
It is fixed on the PFI.
So far only planes are fitted (``gammaOrder`` 1:
:math:`\mathrm{corrSky} = 1 + \gamma_0 x/R + \gamma_1 y/R`);
the file format allows higher orders.
The ``fiberNorms`` come from the dome quartz, which lights the PFI differently from the sky;
:math:`\gamma` is what the screen correction used in making the ``fiberNorms`` leaves of that difference.
It applies whatever the cobras' state, and has no constant term (an overall level is the flux calibration's).
A model without :math:`\gamma` (or an arm without it) has :math:`\gamma = 0`,
and ``thetaPhiCorrection.doSkyCorrection=False`` turns it off.
Because :math:`\gamma` depends on the screen correction,
the ``fiberNorms`` used with a model must be made with the screen correction it was measured with
(recorded in the model's ``ALPHA`` table, ``SAMPLE``).

:math:`\delta_\mathrm{run}` comes from the ``thetaPhiHome_calib`` certified for the exposure's date:
each run's :math:`\delta` is certified from the run's first night until the next run's,
so a run without scans uses the previous run's.

What was applied is recorded in the ``pfsArm``'s ``NOTES``:
the product of everything applied to the norm, minus 1, is ``pfiCorrection``
(as before, ``NORM *= 1 + pfiCorrection``);
the black-spot correction is applied and recorded separately (``blackSpotCorrection``).
The ``pfsArm``'s header records which calibrations were used:
the smooth model's ``modelId`` (``PFS.THETAPHIMODEL.ID``)
and the run whose :math:`\delta` was applied (``PFS.THETAPHIHOME.RUN``).
``MeasureSkyNormsTask`` removes both before measuring,
so ``skyNorms`` stay relative to the ``fiberNorms`` alone,
whatever corrections a reduction applied.
(A later ticket, `PIPE2D-2009 <https://pfs-jira.naoj.org/jira/browse/PIPE2D-2009>`_,
records each term separately, with a version number for the model.)


.. _thetaphi-smooth:

The smooth model
----------------

The model
^^^^^^^^^

For each fiber the flux at cobra angles :math:`(\theta, \phi)` is modelled as

.. math::

   \mathrm{flux}(\theta, \phi) = h\,\bigl(1 + s(\theta, \phi)\bigr) \quad
   [\times (1 + \delta_\mathrm{run}) \text{ for a cobraHome exposure}]

where :math:`h` is a level for each night (a nuisance parameter), and

.. math::

   s(\theta, \phi) = \sum_k c_k \bigl[b_k(\theta, \phi) - b_k(\theta_\mathrm{home}, \phi_\mathrm{home})\bigr]

is zero at home.
The basis functions are products :math:`b_k = F_k(m_k \theta)\, G_k(n_k \phi)`
of :math:`\cos`, :math:`\sin` or 1:
all cross terms with :math:`m_k + n_k \le 3` and the pure terms up to the second harmonic,
20 coefficients per fiber.
The file lists the basis explicitly (its ``BASIS`` table),
so a model with a different basis needs no new code.
The basis may also include a ramp in :math:`\theta` (``lin``: :math:`\theta/360` with :math:`\theta` unwrapped,
``THETA_RAMP``), which would let :math:`\theta` and :math:`\theta + 360°` differ;
the current model doesn't use it.

The coefficients are fitted to quartz exposures taken while the cobras scan their patrol regions
(the theta/phi scans: :math:`\phi` scans at a few :math:`\theta`, and :math:`\theta` scans at a few :math:`\phi`),
with a level for each night and a :math:`\delta` for each run,
fitting :math:`\ln(\mathrm{flux})`, which is linear in the coefficients.
Points closer than 1.2 mm to a black spot are not fitted.

:math:`\delta`
^^^^^^^^^^^^^^

A cobraHome exposure's throughput differs from the smooth surface at home
by :math:`\delta`, about 0.2% rms over the fibers.
It is the cobraHome state, with :math:`\theta` driven into its stop,
not a feature of the patrol region:
quartz points with :math:`\phi` at its stop and :math:`\theta` elsewhere lie on the surface,
and converged positions near home on the sky don't share it.
In that state the fiber also sits 60–70 µm from where its angles put it,
but that displacement along the surface explains only about 5% of :math:`\delta`;
whatever displaces the fiber at the stop, probably tilting it too, does the rest.
The ``fiberNorms`` are measured in this state, so every other position is divided by :math:`1 + \delta`.

:math:`\delta` changes from run to run (by 0.048% rms beyond the noise,
and by 1.5–19% in a few fibers when dust arrives on or leaves the home position)
while the smooth model doesn't,
so it is a calibration of its own, ``thetaPhiHome_calib``, one per run,
measured against one smooth model and usable only with it:
each records the ``modelId`` of the model it was measured against.
The current files (written 2026-12-15) cover Runs 26, 28, 29 and 30;
Run 31 had no scans, and uses Run 30's.

:math:`\alpha`
^^^^^^^^^^^^^^

The model is measured with quartz light.
The sky sees most but not all of it:
within each fiber, the sky's variation with position is 0.95 (continuum) or 0.89 (sky lines) times the quartz's.
A single :math:`\alpha` per arm is applied to everything
(in the current file, 0.93 for r and 0.95 for b);
splitting lines from continuum would need a model of the sky spectrum in the correction,
and would gain at most 0.11% (lines) and 0.045% (continuum).

How well does it work?
^^^^^^^^^^^^^^^^^^^^^^

The model is achromatic to 0.06–0.10% from 420 to 870 nm,
so one model serves every arm.
Two independent fits agree to 0.20% rms, out of a 1.2% signal,
and a model fitted to one run predicts another, months later, to 0.23%.


.. _thetaphi-fine:

Each fiber's fine structure
---------------------------

The physical picture
^^^^^^^^^^^^^^^^^^^^

After the smooth model, each fiber still has structure that repeats when its cobra returns to the same place:
two visits of a fiber at the same position on different nights correlate at about 0.56.
On the focal plane it is mostly dips, 0.1–0.3 mm across:
the correlation falls from 0.55–0.60 at the same place to 0.4 at 0.05 mm, and to zero by 1 mm,
the same in every run and for every fiber design.

Most of it is dust on the field element, about 0.5 mm in front of the fibers.
In the quartz scans, beyond 0.15 mm a different fiber at the same place sees as much of it as the fiber itself;
within 0.1–0.15 mm the fiber itself sees more
(0.8 against 0.35–0.45 for other fibers within 50 µm), a part of its own whose cause is unknown.
It is not the cobras' bearings: there is no excess along lines of constant :math:`\theta` or :math:`\phi`.
Sky and quartz see the same dust, down to dips of about −2%;
the deepest quartz dips (below −2.5%) are only about a fifth as deep on the sky.

It is stable for months.
It changed during and after Run 26 (2026-01), when dust moved;
since then, apart from about 40 unresolved spots that changed by 0.5–1.3%,
a run's own layer and the other runs' agree within their errors.

The model
^^^^^^^^^

For each fiber the layer :math:`f(\theta, \phi)` is a Gaussian process
whose kernel is the sum of two Matérn 3/2 terms,
fine (about 2° in both :math:`\theta` and :math:`\phi`) and broad (about 20° by 15°),
with :math:`\theta` differences wrapped.
It is trained on the sky's residuals from the smooth model,
at converged cobra positions (not cobraHome),
pooled over all the runs since the last break, and refitted each run with the new run's data added
(:ref:`thetaphi-running`).
Its mean anywhere is

.. math::

   f(\theta, \phi) = \sum_i w_i \sum_c A_c^2\, M_{3/2}(r_{ic}), \qquad
   r_{ic} = \sqrt{\left(\frac{\Delta\theta_i}{\ell_{\theta,c}}\right)^2 + \left(\frac{\Delta\phi_i}{\ell_{\phi,c}}\right)^2},
   \qquad M_{3/2}(r) = (1 + \sqrt{3}\,r)\,e^{-\sqrt{3}\,r}

so the file holds each fiber's training points :math:`(\theta_i, \phi_i)` and weights :math:`w_i`
(:math:`(K + N)^{-1} y`), about 700 per fiber.
A layer is made for each arm, and records the smooth model it was fitted against;
it is refused with any other.

**It is the sky's correction, applied to all light.**
Quartz light shares only about a quarter of the sky's fine structure,
so for quartz the correction is wrong by about 0.07% rms (0.10% close to the training points).
It is 1 at home, where the flats are taken, so the ``fiberNorms`` are unaffected.

How well does it work?
^^^^^^^^^^^^^^^^^^^^^^

Predicting each night of each fiber from its other nights (r, Runs 28–31),
the layer removes about 26% of the per-visit variance of the sky residuals,
and 22% of the variance of each fiber's nightly offset (0.208 → 0.184% rms).
It works where the fiber has been before:
it removes 42% where a training point lies within half a fine length scale,
and 10% where none lies within two (where only the broad term helps).
Its value grows with the number of nights,
and pooling runs helps:
each run is predicted better from all runs' other nights (27–39% of the variance removed)
than from its own run's (22–37%).

In b, noise dominates (0.95% rms per visit, 0.81% of it noise),
and a layer removes only about 6% per visit, so none is made yet.

Each run, the layer is tested against the new data
(the repeat correlation against the previous run, ``REPEAT_CORR``);
a fiber that fails gets no layer (``NO_LAYER``),
and a low correlation is flagged (``STALE``) as a possible break.
Its error at any position is estimated from the distance to the nearest training point
(``PfsThetaPhiFine.getError``).

.. _thetaphi-fineqa:

The QA product
^^^^^^^^^^^^^^

Each fine layer is written with a ``thetaPhiFineQa`` table (:py:class:`~pfs.datamodel.ThetaPhiFineQa`),
for the same arm and calibration date.
Nothing in the pipeline reads it.
It holds everything needed to refit the layer and to redo its validation:
one row for each fiber in each sky visit, whether or not it trained the layer (``used``).
The r table of 2026-12-15 has 1 511 790 rows, 1 231 785 of them used
(2024 fibers, 843 visits on 40 nights from 2026-05-05 to 2026-11-16; Runs 28, 30 and 31), and is 56 MB.

``y``
   The fiber's residual in that visit (a fraction): its skyNorm (sky lines) divided by the smooth model,
   less a robust order-4 polynomial in :math:`(x, y)` and an offset for each spectrograph, fitted to the visit,
   less the fiber's median over its run (which removes :math:`\delta` and anything else constant within a run).
   The polynomial and the median are fitted without points within 2 mm of a black spot.
   The rms of the used points is 0.39%.
``sigma``
   The noise term of the layer's Gaussian process, :math:`\sqrt{N\,\mathrm{var}(y)}`, the same for every point
   (0.21% in r: ``N_NOISE`` = 0.29 and ``VAR_E`` = 0.150 %² in the layer's header).
   The layer also has a term shared by a fiber's visits on the same night (``D_DRIFT``, 0.14 of ``VAR_E``).
``looPred``
   The layer's prediction for the point from all the fiber's points on other nights, with the same kernel and terms;
   NaN for points that aren't used.
   A fiber's ``VAR_REMOVED`` in the layer is :math:`1 - \langle(y - \mathrm{looPred})^2\rangle / \langle y^2\rangle`
   over its points.
``night``, ``visit``, ``theta``, ``phi``
   The visit's night (ISO date of the evening), its number, and the cobra's angles (degrees).
``used``
   Whether the point trained the layer.
   Points within 2 mm of a black spot aren't used, nor are those above +4 robust σ;
   none are dropped below, since the dust's dips are one-sided.
   In the 2026-12-15 r table, 276 751 points are below the clip and so dropped for a black spot,
   and 3 254 are above it.
``source``
   For now always ``sky``: quartz points aren't used.

To look at one fiber's residuals and the layer's predictions::

   from pfs.datamodel import ThetaPhiFineQa

   qa = ThetaPhiFineQa.readFits("thetaPhiFineQa-2026-12-15-r.fits")
   ii = (qa.fiberId == 1234) & qa.used
   theta, phi, y, looPred = qa.theta[ii], qa.phi[ii], qa.y[ii], qa.looPred[ii]

The weights in ``thetaPhiFine`` are :math:`(K + N)^{-1} y` for the used points,
with :math:`K` from the layer's kernel and the drift term between points on the same night.


.. _thetaphi-running:

Running, reading and changing it
--------------------------------

Making the calibrations
^^^^^^^^^^^^^^^^^^^^^^^

For now the calibrations are written by a script from the analysis code that fits them
(the smooth model from the theta/phi scans; the fine layer from the sky);
a pipeline task to fit them will follow.
They are certified like other calibrations:

* **The smooth model** when a break is seen (dust moving, cleaning, hardware work);
  it is stable for at least a year.
  A new model needs a new :math:`\delta` and fine layer fitted against it.
* **Each run, a** :math:`\delta` **and a fine layer**, certified together.
  :math:`\delta` comes from the run's home quartzes, tied to the surface by a short theta/phi scan on some nights;
  a run with no scans keeps the previous run's.
  The fine layer adds the run's sky data to all the runs since the last break and is refitted;
  runs half a year or more old are weighted down
  (their same-place correlation with the newest run is about a quarter lower).
  The previous run's layer serves the first nights of a new run until the new one is certified.
  The repeat correlation against the previous runs (``REPEAT_CORR``) decides whether there has been a break,
  and so where the pool starts.

The data:
the theta/phi quartz scans (rotator at 0, at the zenith; broken cobras should be disabled while scanning);
the nightly home quartzes as references, from the 30 s exposures only
(the 12 s dot-roach exposures are windowed and differ by a fixed pattern);
and the raw ``skyNorms`` of every visit, from SKY fibers and SCIENCE fibers off bright targets.

Applying them
^^^^^^^^^^^^^

The corrections are applied by ``reduceExposure`` with ``doApplyThetaPhi``
(and ``doApplyPfiCorrection``, of which they are a part).
``doApplyThetaPhi`` is not yet on by default, and the terms it replaces are still on by default,
so a reduction that applies them must turn those off itself:

.. code-block:: sh

   pipetask run ... \
       -c reduceExposure:doApplyThetaPhi=True \
       -c reduceExposure:doApplySkyNorms=False \
       -c reduceExposure:pfiCorrection.doEdge=False \
       -c reduceExposure:pfiCorrection.doFibers=False

The fine layer can be turned off with ``reduceExposure:thetaPhiCorrection.doFine=False``,
and the sky's correction with ``reduceExposure:thetaPhiCorrection.doSkyCorrection=False``.

Reading them
^^^^^^^^^^^^

.. code-block:: python

   model = butler.get("thetaPhiModel_calib", instrument="PFS", visit=148258)
   home = butler.get("thetaPhiHome_calib", instrument="PFS", visit=148258)
   fine = butler.get("thetaPhiFine_calib", instrument="PFS", arm="r", visit=148258)
   home.checkSmoothModel(model)                     # raise if they don't belong together
   fine.checkSmoothModel(model)

   pfsConfig = butler.get("pfsConfig", visit=148258)
   s = model.evaluate(pfsConfig.fiberId, pfsConfig.cobraTheta, pfsConfig.cobraPhi)
   f = fine.evaluate(pfsConfig.fiberId, pfsConfig.cobraTheta, pfsConfig.cobraPhi)
   sky = model.getSkyCorrection(pfsConfig.pfiCenter[:, 0], pfsConfig.pfiCenter[:, 1], "r")   # corrSky

What was applied to a ``pfsArm`` is in its ``NOTES`` (``pfiCorrection``; see above).

Changing them
^^^^^^^^^^^^^

To test a new model on reduced data, remove what was applied and apply the new one:
divide each fiber's norm by :math:`1 + \mathrm{pfiCorrection}`,
then multiply it by the new factors
(``PfsThetaPhiModel.getCorrection``, given the run's ``PfsThetaPhiHome``, ``PfsThetaPhiFine.getCorrection``,
and, for the sky, ``PfsThetaPhiModel.getSkyCorrection``).
A new smooth model needs a new :math:`\delta` for each run, measured against it.
``skyNorms`` need no such step: they are always relative to the ``fiberNorms`` alone.


The objects the butler returns
------------------------------

The file formats are described in the datamodel;
this section describes the python objects.
Angles are in degrees, as in the ``pfsConfig`` (see Conventions);
models and errors are fractions.

.. py:class:: pfs.datamodel.PfsThetaPhiModel

   The smooth model of every fiber in the PFI.

   .. py:method:: evaluate(fiberId, theta, phi) -> numpy.ndarray

      The deviation :math:`s` at :math:`(\theta, \phi)`, vectorised;
      zero at home, NaN for unknown fibers or fibers with no model.

   .. py:method:: getCorrection(fiberId, theta, phi, arm: str, isCobraHome, home: PfsThetaPhiHome) -> numpy.ndarray

      The factor :math:`(1 + \alpha_\mathrm{arm} s)/(1 + \delta_\mathrm{run})`,
      1 where ``isCobraHome``, NaN where there's no usable model or no :math:`\delta`.
      ``home`` supplies :math:`\delta` for the exposure's run (and must belong to this model);
      ``isCobraHome`` is decided by the caller from ``cobraCommand``.

   .. py:method:: getSkyCorrection(x, y, arm: str) -> numpy.ndarray

      The factor :math:`\mathrm{corrSky}` for spectra of the sky, at PFI positions :math:`x, y` (mm);
      1 if the arm has no :math:`\gamma`, NaN where the position is unknown.

   .. py:method:: isGood(fiberId, badFlags=None) -> numpy.ndarray

      Whether each fiber has a usable model (not ``NO_MODEL`` or ``FIT_FAILED``).

   .. py:attribute:: gamma
      :type: dict[str, numpy.ndarray]

      The coefficients :math:`\gamma_k` of the sky's Chebyshev polynomial for each arm that has one
      (``GAMMA``), in the order of ``pfs.datamodel.pfsThetaPhiModel.getGammaTerms(gammaOrder)``.

   .. py:attribute:: gammaOrder
      :type: int

      The polynomial's highest total order (1: a plane; ``GAMMAORD``).

   .. py:attribute:: gammaRadius
      :type: float

      The scale :math:`R` of its positions, mm (``GAMMARAD``).

   .. py:attribute:: modelId
      :type: str

      A unique identifier of the model (``MODEL_ID``), recorded by the fine layers
      and :math:`\delta` files measured against it (``SMOOTH_ID``), and in the header of each ``pfsArm`` it corrects (``PFS.THETAPHIMODEL.ID``).

.. py:class:: pfs.datamodel.PfsThetaPhiHome

   Each fiber's cobraHome offset for one run.

   .. py:method:: getHomeOffset(fiberId) -> numpy.ndarray

      :math:`\delta`, vectorised; NaN for unknown fibers or where it wasn't measured.

   .. py:method:: checkSmoothModel(model: PfsThetaPhiModel)

      Raise ``RuntimeError`` unless :math:`\delta` was measured against ``model``.

   .. py:attribute:: run
      :type: str

      The run's label, recorded in the header of each ``pfsArm`` it corrects (``PFS.THETAPHIHOME.RUN``).

.. py:class:: pfs.datamodel.PfsThetaPhiFine

   Each fiber's fine structure, for one arm.

   .. py:method:: evaluate(fiberId, theta, phi) -> numpy.ndarray

      The layer :math:`f`; 0 for fibers with no layer.

   .. py:method:: getCorrection(fiberId, theta, phi, isCobraHome) -> numpy.ndarray

      The factor :math:`1 + f`; 1 where ``isCobraHome`` or there's no layer.

   .. py:method:: getError(fiberId, theta, phi) -> numpy.ndarray

      The approximate error in :math:`f`, from the distance to the nearest training point.

   .. py:method:: checkSmoothModel(model: PfsThetaPhiModel) -> None

      Raise if the layer wasn't fitted against ``model``.

.. py:class:: pfs.datamodel.ThetaPhiFineQa

   A fine layer's training points and its leave-one-night-out predictions, one row per point
   (``fiberId``, ``visit``, ``night``, ``source``, ``theta``, ``phi``, ``y``, ``sigma``, ``used``, ``looPred``;
   see :ref:`thetaphi-fineqa`). Each column is an array attribute of the same name.

   .. py:method:: readFits(filename: str) -> ThetaPhiFineQa
      :classmethod:

      Read the table from a ``thetaPhiFineQa`` file.

   .. py:method:: writeFits(filename: str) -> None

      Write the table.


Known limitations
-----------------

* At :math:`\phi` below about 20°, quartz light shows a component that varies with :math:`\theta`
  and scales with :math:`\delta`, which the sky doesn't.
  The smooth model is fitted to quartz, so for the sky it is off by up to about :math:`0.1\delta` there
  (about 0.02% for a typical fiber, more for the few with a large :math:`\delta`);
  the fine layer absorbs this where it has data.
  It is not understood, and is being investigated with converged quartz exposures at small :math:`\phi`.
* The sky sees only about 0.8 of :math:`\delta` (measured with quartz); the cause is unknown.
  Fibers normalized with only :math:`\phi` sent home would need no :math:`\delta`.
* The deepest dips in the quartz scans are about five times deeper than on the sky.
  The fine layer follows the sky; why they differ is not yet understood
  (`ENG_DATA-2 <https://pfs-jira.naoj.org/jira/browse/ENG_DATA-2>`_ will look at them in twilight).
* There is no fine layer for b or m yet, and :math:`\alpha` is one number per arm.
* The fine layer helps only where a fiber has been before;
  elsewhere it reverts to zero (its broad term apart).
* For quartz light the fine layer is wrong by about 0.07% rms (it is the sky's correction).
* Until the FPS records ``HOME_BOTH`` (DAMD-200), cobraHome exposures are recognised by
  ``HOME`` together with the angles.
* Until PIPE2D-2009, only the total correction is recorded in a ``pfsArm``, not each term.
