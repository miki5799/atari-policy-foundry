# Review maintenance

These tools operate on retained files and metadata. They do not launch learners
or evaluate policies.

- `prepare_results.py` reads the existing central run records to export compact
  result data, game pages and figures. Run it only on the research checkout with
  its local evidence store available; see its CLI help.
- `check_publication.py` checks the curated review tree and history manifests.
  It uses the Python standard library.

Source snapshots stay byte-identical to their manifests. Update them only by
selecting and recording another original source revision.
