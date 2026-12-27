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
| History search/filter/delete | Persistence and literal customer search passed in browser; risk filtering/deletion still need browser acceptance |
| Monitoring | Page rendered with saved sample data and low-sample warning |
| Empty/invalid/boundary inputs | Invalid CSV and stale-output removal passed; exhaustive browser input matrix remains open |
| Console | No console errors or uncaught page errors captured during expanded run |
| Desktop/mobile | 1440×1000 desktop and 390×844 dashboard/individual checks passed; both mobile screenshots inspected, not all mobile pages |
| Scrolling/layout/buttons | Screenshots and exercised controls provide partial coverage; full keyboard, scrolling and layout review remains open |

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
changed. Docker, Windows, hosted deployment and exhaustive manual Chrome/Edge
acceptance remain unverified. These results are Chromium automation, not a claim
that every requested manual Chrome acceptance case has passed.
