# Release checklist

Run through this list before pushing a tag.

## 1. Checks on the working copy

```bash
python -m pytest tests -q                 # expect 20 passed
python -m rigreuse                        # rewrites results/lacing.csv
python -m rigreuse.audit                  # validation table
python tools/paper_results.py             # manuscript numbers
git status --short                        # only intended files modified
```

`git status` should show the regenerated results as either unchanged or
intentionally updated. If a number moved, update the manuscript before tagging.

## 2. Metadata

- `CITATION.cff`: version, date-released, author list and affiliations.
- `README.md`: the results table, the citation block and the layout.
- `LICENSE`: unchanged (Apache-2.0).

## 3. Commit and tag

```bash
git add -A
git commit -m "Release v1.0.0"
git tag -a v1.0.0 -m "rig-reuse-yield v1.0.0"
git push origin main
git push origin v1.0.0
```

Annotated tags, not lightweight ones: the manuscript's data-availability
statement cites the release DOI, which Zenodo mints from the tag.

## 4. GitHub release

1. Draft a release from tag `v1.0.0`, title "v1.0.0 — manuscript submission".
2. Attach nothing: the archive of the tag is the artefact.
3. Paste the results table from the README into the description.

## 5. Archival DOI

1. Enable the repository in Zenodo (Settings → Integrations).
2. Publish the GitHub release; Zenodo archives the tag and mints a DOI.
3. Put the DOI into `CITATION.cff` (`doi:`), the README, and the manuscript's
   Data Availability Statement, then commit without retagging.

## 6. After publication

Update `CITATION.cff` so that `preferred-citation` carries the journal volume,
pages and DOI instead of `status: submitted`.
