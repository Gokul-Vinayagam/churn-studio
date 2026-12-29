# Current release and repository handoff

Updated 30 December 2026. **READY WITH DOCUMENTED LIMITATIONS.**

Churn Studio is a local customer-churn analytics dashboard, not a chatbot.
The project includes seven Streamlit modules, bundled fitted pipelines and data,
SHAP explanations, SQLite persistence, local MLflow records, a Windows one-file
launcher with logo and Powered by Gokul footer, and a separate white/sky-blue
cursor-responsive 3D download website with an About Gokul section.

## Use the right file

| Item | How to use it |
|---|---|
| `ChurnStudio.exe` | Windows application, approximately 209 MB. Double-click and wait for startup. |
| `ChurnStudio.exe.sha256` | Optional 83-byte verification text. It cannot run or be converted into an app. |
| `Churn-Studio-Interactive-Website.zip` | Extract the website; place the actual EXE beside `index.html` before hosting. The optional checksum is included. |
| GitHub source | Install dependencies using the root README, or build the Windows package using its workflow. |

The site is usable on mobile and desktop; the downloadable application is Windows
x64 only. Mobile-friendly marketing does not imply an Android/iOS application.
See [website setup](../website/README.md) and [Windows instructions](WINDOWS_DESKTOP.md).

## Verified evidence

| Layer | Result | Evidence |
|---|---|---|
| Python application | 56 passed; 91% rounded core coverage; repository validation, offline artifacts and startup passed | [CI](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52576560011) |
| Application browser | 36 interaction checks plus 7 smoke checks, including one HTTP health check; no captured console/page errors | [Chromium run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52352243399) |
| Actual Windows EXE | Build, offline self-test, seven browser pages, prediction/SHAP, CSV upload/export, footer and native launcher persistence passed | [Windows run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52359558671) |
| Interactive website | 13 Chromium check groups; zero uncaught page errors; desktop/mobile/creator screenshots inspected | [Website run](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52576560003) |

Windows binary source: `840468f0d291c23b85646d3cd0ee91e2d488a42a`.
Interactive website package source: `8e4a0e7284f5b6337f0ada3eb97a79e7ffa5ae8d`.
These are intentionally separate artifacts. Later documentation/site changes do
not imply the Windows executable was rebuilt. See [testing](TESTING.md) and
[browser scope](BROWSER_VERIFICATION.md) for reproduction and exact boundaries.

## Preserved delivery checksums

| Artifact | SHA-256 |
|---|---|
| `ChurnStudio.exe` | `156540b1b237227703e2a795e4e44c00bc327ff24d9de3b49d0cbd20cf2527ce` |
| `Churn-Studio-Interactive-Website.zip` | `a504ef0e554a59ef7d4411d1d582662839d20b57d755123a40e6908361010943` |
| Original `Churn-Studio-Final.zip` | `31a6e66ffb1f51b4c88806185559602206bb788c9c30d7001346a89cbebbe980` |

The website package contains eight files and excludes the EXE. Its contents were
matched to GitHub blobs, and ZIP extraction/CRC were verified. The original audit
ZIP is preserved separately; it predates the Windows and website additions.
Checksums identify these exact delivered bytes, not arbitrary future builds.

## Distribution and privacy

The repository is private. No GitHub Release or hosted site has been published.
The verified EXE is available to authorized repository users in the
`ChurnStudio-Windows` workflow artifact while its 14-day retention lasts; the owner
also retains the delivered binary. These temporary artifacts are not permanent
public download links. Source history intentionally excludes executable binaries,
customer databases, private uploads, backups, credentials and local environments.
No private ChatGPT file links or signed artifact URLs are embedded in this repo.

The site uses relative downloads, with no remote assets or telemetry. A future host
must allow the 209,014,742-byte EXE and serve it as a binary instead of rewriting its
URL to HTML. Hosted downloads remain to be verified by the owner after deployment.

## Remaining limitations

- Windows EXE is unsigned; unknown-publisher prompts and first-launch extraction
  are expected. Broad Windows/antivirus and physical-device compatibility are not
  established by CI alone.
- Docker build/runtime and hosted deployment are unverified. No deployment was
  performed. GitHub artifact retention is finite; permanent binary publication
  remains a separate owner decision.
- Chromium automation is not exhaustive manual Chrome/Edge acceptance. All mobile
  dashboard pages, formal accessibility and physical touch devices remain open.
- Website download tests use a harmless fixture. Binary runtime acceptance comes
  from the separate Windows test, not from marketing-site tests.
- This is a single-user portfolio dashboard, without authentication, tenant
  isolation or encrypted SQLite storage. Keep real customer records private.
- The fictional telecom benchmark does not establish production accuracy, fairness,
  causality or financial benefit. High-recall thresholds produce false positives;
  SHAP describes model associations and monitoring lacks real outcome labels.

These limits are also described in the [model card](MODEL_CARD.md),
[security policy](../SECURITY.md) and [deployment guide](DEPLOYMENT.md).
