# Contributing

The package is a reference implementation tied to one published manuscript, so
contributions are welcome mainly in three forms: bug reports, reproduction
failures, and ports of the exact analyses to other rigs.

## Reporting a problem

Open an issue with

- the command you ran and the Python version (`python -V`);
- the output of `python -m rigreuse --check`, if it exists in your version;
- for a numerical disagreement, the value you obtained and the value you
  expected, with the file it came from.

## Submitting a change

1. Fork, branch from `main`, and keep the change focused.
2. Add or update a test in `tests/` for any change to `rigreuse/`. Kernel
   identities are tested to machine precision; validation numbers against the
   audit artefacts are tested to the tolerances stated in the test file.
3. Run the full suite and the two entry points:

   ```bash
   python -m pytest tests -q
   python -m rigreuse
   python -m rigreuse.audit
   ```

4. Open a pull request describing the change and the evidence for it.

## Code style

Standard library plus NumPy only, in `rigreuse/`. Analysis scripts under
`tools/` may use Matplotlib. Keep functions small and named after the quantity
they compute; the manuscript refers to them by equation number in the
docstrings. Do not add a dependency for something the standard library covers.

## Data

Do not add corpus imagery, point clouds or manufacturer calibration files to
the repository, in any form. The derived tables in `data/` are the only data
that may be redistributed. See `docs/DATA.md`.

## Authorship

Authorship follows substantial contribution to the analysis or the software,
and is recorded in `CITATION.cff` and the commit history. The repository's
contributors are the authors of the manuscript: Jue Hou, He Huang and Yufei
Zhou.
