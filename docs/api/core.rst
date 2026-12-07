deckle.core -- the Qt-free core
===============================

.. automodule:: deckle.core

Reading order
-------------

The modules below are listed roughly in the order a page travels through
them: it is described (:mod:`~deckle.core.models`), loaded off disk
(:mod:`~deckle.core.loader`), imposed onto sheets
(:mod:`~deckle.core.layout`, :mod:`~deckle.core.signatures`,
:mod:`~deckle.core.marks`), written out or rasterized
(:mod:`~deckle.core.export`, :mod:`~deckle.core.render`,
:mod:`~deckle.core.pdfium_lock`), persisted
(:mod:`~deckle.core.project_io`), and finally printed
(:mod:`~deckle.core.printing`, :mod:`~deckle.core.profiles`,
:mod:`~deckle.core.print_session`).
:mod:`~deckle.core.calibration_sheet` sits beside
:mod:`~deckle.core.profiles` and deliberately *outside* that chain: it is
the printed target whose whole value is that it does not use the pass
planner. :mod:`~deckle.core.calibration` is its other half, turning what
the operator read off that target back into a
:class:`~deckle.core.profiles.PrinterProfile`, and
:mod:`~deckle.core.calibration_flow` holds the wizard's judgements --
which readings are explicable, and what the two orientations together
mean -- with no Qt in them. :mod:`~deckle.core.report` describes
any of that as JSON for the CLI's ``--json`` flags, and the two log
modules sit underneath all of it.

.. toctree::
   :maxdepth: 1

   core.models
   core.cards
   core.card_presets
   core.card_import
   core.card_pairing
   core.card_layout
   core.card_cuts
   core.card_utilisation
   core.planning
   core.loader
   core.layout
   core.signatures
   core.marks
   core.export
   core.plan_digest
   core.render
   core.pdfium_lock
   core.dummy
   core.locate
   core.paths
   core.schema
   core.paper
   core.project_io
   core.defaults
   core.outputs
   core.printing
   core.recent
   core.profiles
   core.calibration_sheet
   core.calibration
   core.calibration_flow
   core.print_session
   core.schedule
   core.report
   core.session_log
   core.diagnostics
   core.about
