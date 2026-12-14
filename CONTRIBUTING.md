# Contributing

Use Python 3.12 and the setup commands in [README.md](README.md). Install
`requirements-dev.txt` and the editable package before running checks.

1. Make a focused change on a branch. Preserve working paths and imports.
2. Add a regression test for behavioral fixes. Use public or synthetic data and
   temporary databases; never include real customer records.
3. Run the README repository, coverage and release checks, then `git diff --check`,
   `git diff` and `git status --ignored` before committing.
4. Describe the problem, resulting behavior, verification and limitations in a PR.
   Distinguish AppTest from actual browser evidence.

No contribution requires API keys, external inference or paid services. Do not add
network calls to normal prediction or change trained artifacts incidentally.

## Audited baseline

[RELEASE_BASELINE.json](docs/RELEASE_BASELINE.json) records the original ZIP checksum
and preserved-file hashes. The repository checker verifies them without unpickling.
An intentional application/model change needs a reviewed audit baseline and new
validation; do not just rewrite hashes to silence a failure.

## Optional model research

These commands overwrite model/analysis artifacts. Use a disposable copy or an
explicitly authorized research branch, never the setup path for this release:

```sh
python -m churn.train
python -m churn.explain
python scripts/build_analysis.py
```

`python scripts/build_analysis.py --inprocess` supports hosts without Jupyter kernel
sockets. A new model release needs independent holdout evaluation, new integrity
hashes, calibration/threshold checks and updated documentation.

`python scripts/relocate_mlflow.py` repairs local MLflow file URIs after copying.
The app reads portable exports and does not need this step. Do not commit relocated
paths or unreviewed experimental runs. The baseline check identifies those edits;
review and restore only your own relocation changes before committing.

## Privacy, licensing and publication

Follow [SECURITY.md](SECURITY.md). Ignore rules are not a guarantee: force-added
files and arbitrarily named text can still contain private data. Review all new
files. Submit only material you have rights to contribute; preserve existing MIT,
IBM and dependency notices.

Creating a remote, pushing, publishing a release or deploying requires the project
owner's explicit approval. This preparation does not authorize publication.
