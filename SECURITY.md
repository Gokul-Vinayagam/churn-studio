# Security policy

Churn Studio is a local, single-user portfolio app without authentication,
authorization or tenant isolation. Keep the normal launch bound to loopback.
Public demo mode requires `CHURN_READ_ONLY=true` and public sample data; read-only
mode is not authentication.

## Reporting vulnerabilities

Do not put credentials, private records, databases or personal-data exploits in
public issues. Before publication, contact the owner privately through the existing
communication channel. After publication, use GitHub private vulnerability reporting
**if enabled by the owner**. A dedicated security contact and support/response-time
commitment have not yet been configured. The audited application is version 1.0.0.

Provide the affected version, synthetic reproduction, impact and possible mitigation.
Do not send a production token or live customer database.

## Data and model safety

- Keep secrets, uploads, exports, backups and all SQLite files outside Git. Prefer
  an absolute `CHURN_DB_PATH` outside the repository. SQLite initializes itself.
- The bundled IBM data is public fictional benchmark data. Real customer data must
  not replace it in the repository. Protect private files and their retention.
- SQLite and backups are not encrypted by the app. Public demo mode hides history
  and disables persistence controls. Validation counters are aggregate-only.
- Joblib/pickle loading can execute code. Use only trusted bundled or reviewed model
  artifacts. Hash manifests detect corruption, not hostile replacement of both the
  model and manifest. The UI does not accept model uploads.

## Dependencies and repository checks

Direct dependencies are pinned. Review upgrades for compatibility with serialized
models. CI uses read-only permissions, pinned action commits and no user-provided
secrets. A complete dependency vulnerability audit is not claimed.

`python scripts/check_repository.py` checks Git candidates and tracked files for
forbidden paths and common secret patterns, verifies approved artifact hashes, and
validates configuration and local documentation links. It reports locations and
pattern names, never matched secret values. It is a best-effort static check, not
penetration testing or proof that every possible secret is absent.

Before publication, review the staged diff and configure available private reporting,
branch protections and secret-protection controls. Do not claim they are enabled
until actually configured and verified.
