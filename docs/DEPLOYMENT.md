# Deployment and free-service assessment

Verified documentation on 14 December 2026. **No public deployment was performed.**
The application was executed and tested inside the cloud workspace. Docker files
and a GitHub Actions workflow are supplied; their remote execution is not claimed.

## Selected optional host: Streamlit Community Cloud

It runs the existing Python application directly and is advertised as free.
No separate frontend, paid API, payment-backed database, or remote inference is
needed. Deployment requires a user-owned GitHub repository and a Streamlit account.

1. Upload this project to a GitHub repository, excluding `.env`, database files,
   private datasets, uploads and backups. Include the bundled models, sample CSV,
   reports and source. The included `.gitignore` protects ordinary runtime files.
2. In Community Cloud, create an app from that repository with entrypoint
   `app/main.py`; select **Python 3.12** in advanced settings.
3. Set `CHURN_READ_ONLY=true` as an environment variable. Alternatively, add
   `CHURN_READ_ONLY = "true"` at the root of Streamlit secrets; Streamlit exposes
   root-level secrets as environment variables. Do not put it inside a table.
4. Use the included `requirements.txt`. The CPU-only XGBoost wheel reduces install
   size; models are already trained. Do not retrain on free hosting.
5. Confirm health/startup, all seven pages, a prediction, CSV download and SHAP
   after deployment. Only then describe it as live. Share only IBM sample data.

The host's published approximate resource limits are 0.078–2 CPU cores,
690 MB–2.7 GB RAM, and up to 50 GB disk; the documentation labels these figures
as February 2024 estimates and says limits can change. Apps without traffic for
12 hours sleep. These are ceilings/availability estimates, not guaranteed capacity.
Local filesystem persistence must not be relied on across rebuilds or redeployment.
Public demo mode hides operational records and disables history writes, exports,
backups and deletions. Uploads remain in each browser session's memory and scoring
runs on the host; do not upload confidential data to a public demo.

Sources:
- https://docs.streamlit.io/deploy/streamlit-community-cloud
- https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management

## Alternatives assessed

| Service | Free-tier characteristics checked | Decision |
|---|---|---|
| Vercel Hobby | Personal/noncommercial free plan; bounded serverless invocations, Python functions and bundle limits | Not selected: Streamlit needs a long-running server/WebSocket connection and persistent SQLite is incompatible with ordinary stateless functions |
| Firebase Hosting | Static hosting alone cannot execute Python; Cloud Run integration requires a Cloud Billing account and upgrades Spark to Blaze | Not selected under the no-payment-required constraint |
| Supabase Free | 500 MB database, 1 GB file storage, 5 GB egress; two active projects; pauses after one inactive week | Not a Python ML application host; unnecessary optional network dependency |
| Local Docker | No cloud service, no account, persistent named volume | Supplied for reproducible private execution; engine/build unavailable in this workspace |

Sources:
- https://vercel.com/docs/plans/hobby
- https://vercel.com/docs/functions/limitations
- https://firebase.google.com/docs/hosting/cloud-run
- https://supabase.com/pricing

## Docker

```sh
docker compose -f deployment/compose.yaml up --build
```

Open `http://localhost:8501`. Compose binds to loopback and keeps SQLite in a
named volume. The container runs as UID 10001 and includes a health check.
`docker compose down` preserves the volume; `down -v` destroys it. Do not expose
the private app directly to the internet. A real team deployment needs approved
authentication, authorization, TLS, tenant isolation and operational backups;
those are outside this single-user portfolio application's trust boundary.

## Final release audit clarification

The documented Python launch is verified in a newly created Python 3.12 virtual
environment. Dependency resolution passes `pip check`. Entry point, project-relative
paths, root requirements and Streamlit configuration are present. The official
Community Cloud deployment and secrets instructions were rechecked during the
audit; this is configuration review, not a hosted deployment test. No service
was published, no account was created and no paid dependency was introduced.
