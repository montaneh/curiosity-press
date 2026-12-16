# Curiosity Press

Build a personal newspaper from the reader's own sources and editorial choices. The default workflow is fully offline. Keep branding, topics, sources, selection rules, visual style and the canonical URL in user configuration. Use synthetic inputs and reserved example domains in this project.

* Work from this directory with Python 3.10+ and its standard library. Run `python3 -B -m unittest discover -s tests -v` and `python3 -B verify.py` before handing off changes.
* Keep the downloadable settings in `studio.html` compatible with `examples/coast.json`. Update CLI tests and the editor when the schema changes.
* Treat input text as untrusted. Render text safely, include only selected items in output, and keep local paths and editorial rejects out of the site.
* Keep work on the reader's own checkout. Never publish, schedule, or access accounts without user authorization. Never commit private editorial material, credentials, private feeds, analytics settings or site data to the upstream project. Treat a push of an issue to a configured fork as a public action.
* For creating editions see skills/curiosity-press/SKILL.md. desk.html, curiosity.press and examples/press.json use the edition contract. Keep them in sync. The offline snapshot path is separate.
* For a recurring newspaper, see docs/NEWSROOM.md. Keep local settings, private notes, backups, draft revisions and source reports outside the public build. Agent handoffs and timers end at review. Only the reader can approve a specific version for the configured destination.
* Test the newsroom with synthetic data in a disposable --home. Never use an existing personal newsroom or a real Fork as a test fixture. See CONTRIBUTING.md for optional browser regressions.
* Public source examples must be fictional. Only use the optional networked automation path with approved public feeds and a trusted endpoint.
* Read README.md and docs/CONTINUE.md for expected behavior and open design choices.
