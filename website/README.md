# Churn Studio · Interactive 3D download website

A standalone white-and-sky-blue responsive download page. No framework build, package installation,
external fonts, CDN, analytics or API keys. Uses CSS 3D transforms and a projected
3D canvas particle sphere, with a pause button and reduced-motion support.

## Publish your folder

1. Extract `Churn-Studio-Interactive-Website.zip`.
2. Put the verified `ChurnStudio.exe` beside `index.html`, keeping the exact name
   and capitalization. The EXE is deliberately NOT inside the website-only ZIP.
3. Upload the contents of this folder to your static host, including `assets/`,
   `styles.css`, `app.js` and `ChurnStudio.exe.sha256`. Keep the executable in this
   same folder. No deployment has been performed for you.
4. Open your hosted page and test both Windows download buttons. Your host must
   allow a 209,014,742-byte EXE and binary downloads. Configure `.exe` as
   `application/octet-stream` with attachment disposition if the host supports it.
   Do not rewrite missing `.exe` requests to your HTML page.

The buttons use relative `href="ChurnStudio.exe"` and `download`, so the site works
at a domain root or in a subdirectory. The page shows a setup note when an HTTP
HEAD request reports the EXE is missing. Hosts that block HEAD may show that note
even if GET downloads work. Opening `index.html` locally is also supported; some
browsers handle local-file downloads differently, so verify on your actual host.

## Local preview

From this folder, run `python -m http.server 8080 --bind 127.0.0.1` and open
`http://127.0.0.1:8080`. Python is only needed for this optional preview, not for
hosting the static files or running the Windows application.

## Verified application

- Windows app source: `840468f0d291c23b85646d3cd0ee91e2d488a42a`.
- EXE SHA-256: `156540b1b237227703e2a795e4e44c00bc327ff24d9de3b49d0cbd20cf2527ce`.
- The EXE is unsigned; no code-signing certificate has been purchased.
- Both images of the dashboard/SHAP are genuine application screenshots already
  retained in the project. The 3D hero is decorative, not a live customer feed.
- All model metrics are from the project README/evaluation report. No user counts,
  testimonials, production guarantees or fake certification badges are used.
- Creator: Gokul Vinayagam; profile: https://github.com/Gokul-Vinayagam.
- Repository links may require access while the GitHub repository is private.

If you replace the EXE, update its size, checksum, and compatibility information
in the page and checksum file. Never publish private customer databases/uploads.
Do not add executable binaries to Git; keep them in this deployment folder only.
The developer/browser tests live outside this public folder.

## Interactive 3D edition

Fine-pointer desktop users get a cursor light, decorative cursor halo, spring-smoothed
hero parallax, a reactive particle sphere and tilt/glare on feature and creator cards.
The native cursor stays visible. These effects never intercept clicks.
Touch/narrow viewports keep the automatic decorative scene without hover controls.
Pause motion and reduced-motion preferences reset and disable pointer animation.
The creator profile uses a monogram, not a fabricated photo or invented credentials.
