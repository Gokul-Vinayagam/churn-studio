# Publication preparation

> Historical initial-publication record. Later Windows, browser and website
> verification supersedes the earlier limitations below; see the
> [current release guide](CURRENT_RELEASE.md). The repository remains private.

The owner approved creating the private `Gokul-Vinayagam/churn-studio` repository
and pushing the prepared project. No release publication or deployment is authorized.

The private repository has been created at
https://github.com/Gokul-Vinayagam/churn-studio. The publication check passes all
56 automated tests and retains 90.93% core coverage. MLflow relocation was tested
in an isolated copy: all three run records and model artifacts are readable.

Before the initial commit, machine-specific paths in 12 metadata/report files were
made portable: MLflow artifact locations and training-source tags now use relative
paths; the CSV experiment export retains its original metrics and run IDs; audit
interpreter locations are explicitly redacted; the historical preparation document
uses a repository-root label. No application behavior, tests, data, model weights,
preprocessing or SHAP artifacts changed. The original final ZIP remains unchanged.

The original hashes remain in `docs/RELEASE_BASELINE.json`. Its separate
`publication_sanitized_files` section records original and sanitized hashes for
11 previously preserved files. The twelfth file is the newly created historical
preparation report. This is a documented publication-only exception, not a new
model baseline. The repository validator checks the sanitized hashes and rejects
future machine-specific path disclosures.

The original preparation report describes the earlier local-only snapshot. Its
byte-preservation counts and Git state apply before this documented sanitation.
Generated local evidence remains ignored. Use the standard relocation script in a
local working copy if the MLflow SDK needs absolute file-store URIs after moving it;
do not commit those local URI changes.

Validation retains the release's limitations: AppTest is not Chrome acceptance;
Docker, Windows and hosted deployment are unverified. GitHub Actions status must be
read from the actual remote run after pushing, not inferred from local tests.

## Hosted verification

The [first GitHub Actions run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/49326468467)
succeeded on commit `37c4b5b`: 56 tests passed, 90.93% core coverage, repository
validation, offline artifact checks and HTTP startup passed. The optional browser
job was skipped. All 169 repository files were verified against the local Git tree.
The repository is private; no release or deployment was published. A subsequent
documentation-only correction fixes the README model-table separator and records
this hosted evidence without changing application code or trained artifacts.

## Current repository handoff

The approved application/browser improvements, Windows launcher/build workflow,
logo and footer, and interactive 3D download website are merged into `main`.
The creator section identifies Gokul Vinayagam and links to the verified profile.
The original release archive and separately delivered EXE/site archives remain
preserved. This finalization updates documentation without changing application
behavior or trained artifacts. The repository stays private; no public release,
site deployment or hosting is created by this handoff.
