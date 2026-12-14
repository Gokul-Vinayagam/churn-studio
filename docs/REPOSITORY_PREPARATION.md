# Churn Studio — GitHub repository preparation

Date: 14 December 2026

**Status: PREPARED LOCALLY — AWAITING EXPLICIT PUBLICATION APPROVAL.**
The application release remains READY WITH DOCUMENTED LIMITATIONS.
No remote repository, push, release, hosting or deployment was created.

## Source and release preservation

The preparation copy was extracted directly from `Churn-Studio-Final.zip`. Its
SHA-256 matched the supplied value, all 180 extracted files were compared to ZIP
bytes, and the existing source copy also matched every archived file before edits.

Original archive SHA-256:
`31a6e66ffb1f51b4c88806185559602206bb788c9c30d7001346a89cbebbe980`

The original archive remains separate and unchanged. Application source, tests,
models, fitted preprocessing, public data, notebook, configs, runtime requirements,
launchers, Dockerfile and all original MLflow runs remain byte-identical. In total,
152 original files are retained unchanged, including verification of their Git-index
bytes. The 22 omitted files are historical logs/XML/freeze output, preserved in the
original archive. No shipped model was retrained or replaced; test-only model fits
used temporary artifacts.

## Verification results

| Check | Result |
|---|---|
| Fresh Python 3.12 virtual environment; runtime/dev dependencies; editable install | Passed |
| Dependency consistency (`pip check`) | Passed; no broken requirements |
| Existing automated suite | **56 passed, 0 failed, 0 errors, 0 skipped**, 33.20 seconds |
| Core coverage | **391/430 statements = 90.93%**, displayed as 91%; CI floor 90% |
| All seven dashboard modules | Passed through Streamlit AppTest; not browser acceptance |
| All three stored model evaluations | Independently recomputed and matched |
| Offline loading/prediction and SHAP | Passed with network connections blocked during core checks |
| Individual vs batch predictions; SHAP probability additivity | Passed |
| SQLite save, reopen, backup, restore and post-restore writes | Passed |
| Documented Python startup on 127.0.0.1:8501 | Health `ok`, HTTP root 200; temporary isolated database |
| README Python sample and model comparison values | Passed against actual API and stored metrics |
| Python/JSON/TOML/YAML/notebook validation | Passed |
| Internal Markdown links and anchors | Passed |
| Ignore rules | 15 probes passed, including secrets, SQLite/WAL, private CSVs and new MLflow runs |
| Secret/data scan | No findings among 168 candidate files; no runtime customer database included |
| Validator negative probes | Dummy-token, unapproved-CSV and broken-link fixtures were correctly rejected and removed |
| Shell syntax and Git whitespace check | Passed; existing Markdown hard-break whitespace explicitly allowed |
| Preserved release/model/data hashes | Passed |
| Chrome acceptance | Blocked by missing browser binaries/private bridge; 0 browser passes, 14 checks still unperformed |
| Docker, Windows launcher, hosted Actions and hosted deployment | Not executed here |

Local test and coverage evidence is generated under ignored `reports/ci/`. The
separate verification evidence archive preserves these outputs; they are not
committed to the source repository. The current run contains no application test
failures. Negative validator probes were expected rejection checks, not failures
of application tests.

## Security and licensing review

The scanner checks candidate/tracked bytes for common key/token formats, private
key headers, literal credential assignments, credential-bearing URLs, forbidden
file names, SQLite signatures and unapproved tabular data. All candidate files were
scanned; compressed model internals are not decompiled. Model and data integrity
is additionally verified against the audited hashes. The existing public IBM data
and derived reference/sample files were retained; private runtime data was excluded.

No API key, credential, password or token match was found. This is a best-effort
pattern and provenance review, not proof that arbitrary secrets cannot exist and
not a dependency CVE or penetration audit. Standalone gitleaks/trufflehog tools
were unavailable. No user credentials were needed or introduced.

The pre-existing MIT license was preserved unchanged. IBM's repository publishes
Apache-2.0; its bundled notice and provenance were retained. No separately downloaded
pretrained weights were found. Contributor ownership and all downstream legal uses
are not independently certified; see `docs/LICENSING.md` before publication.

## CI status

`.github/workflows/test.yml` uses Python 3.12 and Ubuntu 24.04, fixed action commits,
read-only repository permissions, disabled checkout credential persistence, pip
caching, concurrency cancellation and job timeouts. It installs dependencies,
validates files/configuration/links/hygiene, runs all tests with XML/HTML coverage
and JUnit output, and runs the offline release/startup check. Artifacts expire after
14 days. No user-provided secrets, paid integration or external coverage service
is required.

Core commands were executed locally in the fresh environment. YAML and workflow
configuration checks passed. Hosted GitHub Actions have **not** run; neither Docker,
`act` nor `actionlint` was available. A manual input enables the retained Chromium
smoke job; it removes stale browser evidence before attempting setup. That job is
unverified and is only a subset of full browser acceptance. No CI badge is claimed.

## Files changed from the audited release

- `.dockerignore`
- `.github/workflows/test.yml`
- `.gitignore`
- `README.md`
- `docs/TESTING.md`
- `requirements-dev.txt`

## Files created

- `.gitattributes`
- `CONTRIBUTING.md`
- `SECURITY.md`
- `docs/FEATURES.md`
- `docs/LICENSING.md`
- `docs/PORTFOLIO.md`
- `docs/RELEASE_BASELINE.json`
- `docs/REPOSITORY_PREPARATION.md`
- `reports/README.md`
- `scripts/check_repository.py`

## Historical generated files omitted from the repository copy

These remain intact in the original final ZIP.

- `reports/app-startup.log`
- `reports/audit-baseline.log`
- `reports/audit-baseline.xml`
- `reports/audit-clean-install.log`
- `reports/audit-core-and-startup.log`
- `reports/audit-coverage.xml`
- `reports/audit-extracted-runtime.log`
- `reports/audit-mlflow-relocation.log`
- `reports/audit-regressions-before.log`
- `reports/audit-runtime-freeze.txt`
- `reports/audit-runtime-pip-check.log`
- `reports/audit-runtime-ui.log`
- `reports/audit-tests.log`
- `reports/audit-tests.xml`
- `reports/browser-server.log`
- `reports/browser-test.log`
- `reports/coverage.xml`
- `reports/notebook.log`
- `reports/pytest.xml`
- `reports/shap.log`
- `reports/tests.log`
- `reports/training.log`

## Proposed repository presentation

- **Name:** `churn-studio`
- **Description:** Offline-capable customer churn analytics with seven Streamlit modules, trained ML pipelines, SHAP explanations, SQLite history and MLflow tracking.
- **Topics:** `python`, `streamlit`, `machine-learning`, `customer-churn`, `xgboost`, `scikit-learn`, `shap`, `explainable-ai`, `mlflow`, `sqlite`, `data-science`, `portfolio-project`, `offline-first`.
- **Website:** none; no verified hosted deployment exists.

## Final structure

| Path | Role |
|---|---|
| `README.md`, `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md` | Project entry, existing license, contribution and security guidance |
| `.gitignore`, `.gitattributes`, `.dockerignore`, `.env.example` | Hygiene, byte/line-ending policy and local configuration |
| `requirements.txt`, `requirements-dev.txt`, `requirements-lock.txt`, `pyproject.toml` | Runtime/development dependencies and package configuration |
| `app/main.py`, `src/churn/` | Original dashboard and application modules |
| `configs/`, `.streamlit/` | Feature/training and dashboard configuration |
| `models/`, `data/` | Required trained models, public dataset, provenance and samples |
| `database/README.md` | Persistence guide; no database shipped |
| `mlruns/`, `notebooks/`, `reports/` | Genuine experiment records, executed analysis and measured reports |
| `tests/`, `scripts/` | Original tests/utilities plus repository validator |
| `docs/` | Architecture, features, model card, licensing, deployment, audit and preparation records |
| `deployment/compose.yaml`, `Dockerfile`, `run.sh`, `run.bat` | Original launch/container paths |
| `.github/workflows/test.yml` | Test/coverage workflow and optional manual browser smoke job |

## Location and Git state

Prepared repository:
`<repository-root>`

Git is initialized on `main`; 168 reviewed files are staged for an initial commit.
There are no commits and no remote. Local `.venv`, caches, coverage files, package
metadata and `reports/ci/` are ignored. The source delivery ZIP excludes `.git` and
all ignored files; after extracting it elsewhere, run `git init -b main` before the
repository checker, then use the documented installation commands.

## Remaining limitations and next steps

Browser visuals/upload/download/console/mobile acceptance remain unverified. Docker,
Windows execution, hosted Actions and Community Cloud need independent acceptance.
The optional browser job is not a replacement for the complete 14-item checklist.
Static scanning cannot guarantee absence of every possible secret. The MLflow file
store retains original absolute URIs; use the documented relocation utility locally
and avoid committing machine-specific changes. The Python 3.12 Linux runtime is
verified; other platforms and future dependency changes need compatibility tests.

The benchmark is fictional and cross-sectional. There is no authentication, tenant
isolation, encrypted application database or outcome-label ingestion. SHAP/PSI and
retention suggestions have the limitations described in the README/model card.
No claim of real-world fairness, causal benefit or production accuracy is made.

After explicit owner approval only: choose repository owner/visibility, create the
remote, review and make the initial commit, push, run hosted CI, configure private
security reporting/branch protection, and complete browser acceptance. Obtain separate
approval before publishing a release or deploying. No publication action is pending
or scheduled automatically.
