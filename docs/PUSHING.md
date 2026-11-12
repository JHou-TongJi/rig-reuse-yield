# Pushing this repository to GitHub

The repository is committed and tagged `v1.0.0`. Pushing needs your GitHub
credentials, which are not available inside this environment.

## First push (repository already exists)

```bash
cd H:/ARIS/papers/paper08/rig-reuse-yield
git remote add origin https://github.com/JHou-TongJi/rig-reuse-yield.git   # once
git push -u origin main
git push origin v1.0.0
```

If the remote already has commits that are not in this history, pull first
(`git pull --rebase origin main`) rather than force-pushing.

## If the remote does not exist yet

Create an empty repository named `rig-reuse-yield` on GitHub (no README, no
licence, no .gitignore: all three are already in this history), then run the
three commands above.

## Then

1. GitHub → Releases → *Draft a new release* → choose tag `v1.0.0`.
2. Title `v1.0.0 — manuscript submission`; paste the results table from
   `README.md` into the description.
3. Enable Zenodo, publish the release, and put the minted DOI into
   `CITATION.cff` and the manuscript's Data Availability Statement
   (`docs/RELEASE.md`, steps 5–6).

## Offline copy

`rig-reuse-yield-v1.0.0.bundle` is a complete copy of the history, including the
tag. To clone from it on another machine:

```bash
git clone rig-reuse-yield-v1.0.0.bundle rig-reuse-yield
```

## Checks before pushing

- `python -m pytest tests -q` → 20 passed
- `python -m rigreuse` → writes `results/lacing.csv`
- `python -m rigreuse.audit` → validation table
- `git status --short` → empty
