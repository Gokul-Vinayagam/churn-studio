# Browser verification and remaining acceptance

The original release audit remains historical evidence. Real browser infrastructure
became available through GitHub Actions after publication. Tests run on localhost
inside an isolated runner with temporary SQLite storage and fictional sample data;
no application hosting, public port or external inference is involved.

## Completed runs

- [Original smoke run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/51215025677), source `eb852aa`: passed.
- [Expanded page evidence](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/51216104102), source `eb6946b`: passed with Chromium 151.0.7922.34, seven desktop page assertions, SHAP completion, two mobile width assertions, zero captured console errors and zero uncaught page errors.
- Screenshot review found that the initial mobile width assertions were insufficient: the sidebar overlaid the content during capture. Mobile visual acceptance was therefore not granted from that run. The evidence script now explicitly collapses the sidebar and waits for its geometry before capture.

The [corrected evidence run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52142785239)
on source `2714e5b` passed all nine page/viewport checks and the original smoke
suite. Both mobile screenshots were inspected with the sidebar closed; headings
and controls were unobscured. Console and uncaught page-error lists were empty.

## Final interaction verification — 28 December 2026

[Final browser run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52352243399),
source `cd02f597`, passed **36 expanded browser checks** plus **7 smoke checks**
(one smoke check is HTTP health). Chromium version: **151.0.7922.34**.
Captured console errors: **0**. Uncaught page errors: **0**.

[Python CI on the same source](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52352243406)
passed **56 tests**, with **90.93% core coverage**, repository validation,
offline artifact verification and application startup. Repository checks verified the preserved release files, documentation links,
ignore rules and structured configuration; no secret-pattern findings were reported.

Intermediate interaction runs failed on hidden radio inputs, asynchronous upload
and export refresh, and an open multiselect menu. The harness now uses visible
controls, waits for Streamlit script completion and closes the menu with Escape.
Assertions were retained and the complete suite rerun successfully. No application
bug was established; no application or model changes were needed.

The original `Churn-Studio-Final.zip` is untouched; its recorded audited SHA-256
remains `31a6e66ffb1f51b4c88806185559602206bb788c9c30d7001346a89cbebbe980`.
This pass did not rebuild or replace that release archive.

## Acceptance matrix

| Requested check | Evidence and current scope |
|---|---|
| Dashboard loads | Passed in real Chromium; screenshot inspected |
| All seven pages | Passed automated heading/control checks and screenshot capture; no visible Streamlit exception elements |
| Sidebar navigation | Desktop navigation passed; mobile collapse checked separately |
| Individual prediction | Passed, including SHAP completion and explicit save |
| Batch CSV upload/prediction | Passed with bundled 15-row sample |
| CSV download | Passed; downloaded CSV parsed and all probabilities validated |
| SHAP | Individual and sample explanations completed and plots rendered; additivity remains covered by Python tests |
| Model performance | Charts rendered; screenshot inspected; all model selectors not exhaustively clicked |
| History search/filter/delete | Passed literal search, all three risk filters and exact exported IDs, confirmation-gated deletion, unaffected records and persistence after reload |
| Monitoring | Page rendered with saved sample data and low-sample warning |
| Empty/invalid/boundary inputs | Passed empty input, 18 invalid CSV cases, inclusive numeric and ID boundaries, unknown total charges, 10,000-row acceptance and 10,001-row rejection |
| Console | No console errors or uncaught page errors captured during expanded run |
| Desktop/mobile | 1440×1000 desktop and 390×844 dashboard/individual checks passed; both mobile screenshots inspected, not all mobile pages |
| Scrolling/layout/buttons | Passed Tab/Shift+Tab, Enter submission, arrow-key sidebar navigation, confirmation-gated deletion and keyboard-focused scrolling; formal accessibility audit remains open |

## Reproduce

Install the README dependencies, then:

```sh
python -m pip install playwright==1.62.0
python -m playwright install --with-deps chromium
python scripts/browser_smoke.py
python scripts/browser_evidence.py
```

The second script writes PNGs, console findings, browser version and a JSON report
to ignored `reports/ci/browser/`. Its assertion timeout accounts for first-use SHAP
computation. Failed assertions remain failures: the first evidence run stopped at
five seconds while SHAP was computing; its timeout was corrected and the run passed.
No application defect was established by that failure.

The `Browser evidence` workflow runs on the quality branch and can also be invoked
manually. Workflow artifacts are retained for 14 days. Selected genuine screenshots
are preserved in `docs/images/` so portfolio evidence does not depend on retention.
The preserved screenshots come from run `52142785239`, source `2714e5b`, with public
fictional data. Screenshots are not fabricated, and are not a substitute for tests.

No model, preprocessing, dataset, application source or original release ZIP was
changed during that browser acceptance pass. Subsequent Windows EXE acceptance is
recorded in [Windows instructions](WINDOWS_DESKTOP.md). Docker, hosted deployment
and exhaustive manual Chrome/Edge acceptance remain unverified. These results are
Chromium automation, not a claim that every manual acceptance case has passed.

## Download website — separate acceptance

The [interactive website run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52576560003),
source `8e4a0e7284f5b6337f0ada3eb97a79e7ffa5ae8d`, passed **13 check groups**
with **zero JavaScript page errors**. Real Chromium checked mouse-responsive hero
orientation, all three tilt cards and reset behavior, creator identity/source link,
seven feature explorer states, both EXE links, optional checksum copy/downloads,
FAQ disclosures, navigation and overflow at 1440/768/390/320px, reduced motion,
touch emulation, anchors/images, missing-EXE guidance and no-JavaScript fallback.
Desktop, mobile and creator screenshots were visually inspected.

Download routing uses a harmless fixture, not the real EXE. Actual packaged EXE
acceptance is the separate Windows workflow. Touch emulation does not establish
physical-device acceptance. The website script captures uncaught page errors;
this is not a claim of a separate complete console audit for the website.
No site was deployed. See [website setup](../website/README.md).
