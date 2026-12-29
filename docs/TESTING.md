# Testing and acceptance scope

Run `pytest --cov=churn --cov-report=term-missing` from the repository root.
The suite uses temporary databases; test customer records never enter the shipped
database. The full training smoke test writes models/reports to a temporary folder
and uses the small training grid; it does not replace the final shipped models.
The final models were trained with the full documented grid before evaluation.

## Layers

1. Data tests assert exact IBM counts, blanks, duplicates, categorical domains,
   cross-field dependencies, finite numeric ranges, strict headers, byte/row caps,
   missing targets/features and formula-safe CSV export.
2. Model tests exercise real training for all algorithms, full orchestration,
   split disjointness/stratification, imputer state isolation, manifest checks,
   offline inference and batch/individual equivalence.
3. Explanation tests check that calibrated probability equals the SHAP baseline
   plus contributions and that global reports bind to the same model version.
4. Storage tests cover SQL injection attempts, literal searches, concurrent saves,
   atomic rollback, persistent reopen, filtering/deletion, and backups including WAL.
5. Monitoring tests compare identical distributions (zero PSI) and deliberate
   categorical/numeric shifts.
6. Streamlit AppTest renders all seven modules. It clicks individual prediction,
   computes explanations, saves history, scores a 15-row batch, rejects malformed
   batches, clears stale output, exports backup state and deletes selected records.
   A BytesIO upload substitutes for the uploader because AppTest lacks a file
   setter; all subsequent application code is real.
7. `scripts/browser_smoke.py` starts an isolated app server and checks health,
   browser rendering, real upload/download, history search and mobile overflow.
   This layer was blocked in the original delivery environment, then passed on
   GitHub-hosted Chromium. See [browser verification](BROWSER_VERIFICATION.md).
   The HTTP health check passed. The script remains a manually selected CI job;
   it does not run on ordinary pushes/PRs and does not cover the full 14-item
   browser acceptance checklist.

## Reproduction

```sh
pip install -r requirements-dev.txt
pip install -e . --no-deps
pytest --cov=churn --cov-report=term-missing
pip install playwright==1.62.0
python -m playwright install chromium
python scripts/browser_smoke.py
```

Set `CHURN_CHROMIUM_PATH` only when using an already installed supported Chromium
binary. Leave it unset for Playwright's downloaded browser. The browser test does
not claim success when startup or browser launch fails.

## Repository CI

The Python 3.12 job installs `requirements-dev.txt`, checks dependencies, validates
configuration/documentation and audited hashes, runs all tests with a 90% core
coverage floor, and verifies offline artifacts plus HTTP startup. XML, HTML and
JUnit output goes to ignored `reports/ci/` and is retained as a workflow artifact.
See the exact commands in [README.md](../README.md).

The workflow uses read-only permissions, fixed action commits and no user-provided
secrets. A manual `workflow_dispatch` input enables the separate Chromium smoke job.
The [first hosted Actions run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/49326468467)
passed on commit `37c4b5b`: 56 tests, 90.93% core coverage, repository validation,
offline artifact checks and HTTP startup. The optional browser job was skipped in that first run. It later passed in the
manual run linked in [browser verification](BROWSER_VERIFICATION.md).

Historical logs/XML mentioned in the original audit remain in the separately
preserved final ZIP. They were omitted from the repository copy; current generated
results belong in `reports/ci/`. See [reports/README.md](../reports/README.md).

Notebook code was actually executed in-process with captured rich output because
this workspace cannot start a socket-based Jupyter kernel. The saved notebook has
execution counts and five generated image outputs. It can be re-executed with a
standard Jupyter kernel elsewhere using `python scripts/build_analysis.py`.

Docker build is not part of verified evidence.
Public deployment was deliberately optional; there is no deployed URL to test.

## Final independent release audit

The final clean-environment suite passes 56 tests. Added checks reproduce and fix
CSV ID coercion (including leading zeros and the literal ID NA), normalize SHAP
inputs consistently with prediction, restore a backup to a writable database, and
load models and explain predictions while network connections are blocked.
`python scripts/release_check.py` independently verifies all three stored metric
reports, artifact checksums, offline inference, SHAP, restore and HTTP startup.
Use `--launcher` to exercise `bash run.sh`, including first-time setup.
See `FINAL_RELEASE_AUDIT.md` for evidence and remaining limitations.

## Current desktop and website checks

The [current release guide](CURRENT_RELEASE.md) consolidates later verification.
The expanded application browser suite is `python scripts/browser_interactions.py`;
its passed scope is recorded in [browser verification](BROWSER_VERIFICATION.md).

For the static download website, after installing Playwright and Chromium:

```sh
node --check website/app.js
python scripts/test_website.py
```

The script starts its own localhost server and writes evidence to
`reports/ci/website/`. The [website workflow](../.github/workflows/website.yml)
runs on changes to its site, test script or workflow. It passed 13 browser check
groups; its EXE download fixture verifies routing, not binary execution.

The [Windows workflow](../.github/workflows/windows-exe.yml) builds and runs the
actual one-file application on Windows; acceptance passed on the source version
listed in [Windows instructions](WINDOWS_DESKTOP.md). It is separately invoked and
does not rebuild the EXE for documentation or website-only changes.
