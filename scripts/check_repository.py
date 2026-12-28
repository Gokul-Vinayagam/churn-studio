"""Validate Git candidates, audited artifacts, configuration, links and hygiene.

Read-only except for an optional JSON report. Does not deserialize models or use
the network. Pattern scanning is a guardrail, not a comprehensive secret audit.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
SECRET_PATTERNS = {
    "private-key": rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    "aws-access-key": rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "github-token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b",
    "google-api-key": rb"\bAIza[A-Za-z0-9_-]{35}\b",
    "slack-token": rb"\bxox[baprs]-[A-Za-z0-9-]{20,}\b",
    "stripe-secret": rb"\bsk_live_[A-Za-z0-9]{20,}\b",
    "openai-key": rb"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}\b",
    "credential-url": rb"https?://[^\s/:@]+:[^\s/@]+@",
    "literal-credential": rb'''(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\b\s*[:=]\s*["'][A-Za-z0-9_+/=-]{8,}["']''',
}
TABULAR_SUFFIXES = {".csv", ".tsv", ".parquet", ".xlsx", ".xls", ".feather"}
MACHINE_PATH = re.compile(rb'''(?:file:/{3}|/(?:workspace|mnt/data|home/[^/\s"']+|root|opt/codex|tmp)/|[A-Za-z]:\\(?:Users|workspace)\\)''')


def git(*args, input_text=None):
    return subprocess.run(["git", *args], cwd=ROOT, input=input_text,
                          capture_output=True, text=True, check=False)


def candidates():
    result = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    if result.returncode:
        raise RuntimeError("Run git init in the extracted repository before validation.")
    return sorted(set(filter(None, result.stdout.split("\0"))))


def forbidden(path):
    p = Path(path)
    return (
        bool(set(p.parts) & {"uploads", "exports", "backups", "private", ".venv", "venv", "__pycache__"})
        or bool(re.search(r"\.(?:db|sqlite3?)(?:$|-)", p.name, re.I))
        or p.suffix.lower() in {".bak", ".backup", ".pem", ".key", ".p12", ".pfx", ".log", ".zip"}
        or (p.name.startswith(".env") and p.name != ".env.example")
        or p.name == "secrets.toml"
        or p.name.lower().startswith("credentials")
        or (path.startswith("database/") and path != "database/README.md")
        or path.startswith("reports/ci/")
    )


def anchors(text):
    seen = {}
    output = set()
    for title in re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", text, re.M):
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        count = seen.get(slug, 0)
        output.add(f"{slug}-{count}" if count else slug)
        seen[slug] = count + 1
    return output


def check():
    errors = []
    files = candidates()
    baseline = json.loads((ROOT / "docs/RELEASE_BASELINE.json").read_text())
    preserved = baseline["preserved_files"]
    sanitized = {**baseline.get("publication_sanitized_files", {}), **baseline.get("authorized_desktop_changes", {})}
    allowed_tabular = set(baseline["approved_tabular_files"])
    parsed = {"python": 0, "json": 0, "toml": 0, "yaml": 0, "notebook": 0}
    checked_links = 0
    scanned = 0

    for name, expected in preserved.items():
        if name in sanitized:
            if sanitized[name]["before_sha256"] != expected:
                errors.append(f"Publication exception lacks matching original hash: {name}")
            expected = sanitized[name]["sha256"]
        p = ROOT / name
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            errors.append(f"Audited file missing or changed: {name}")
        if name not in files:
            errors.append(f"Audited file excluded from Git candidates: {name}")

    for name in files:
        p = ROOT / name
        if p.is_symlink():
            errors.append(f"Review symlink before publication: {name}")
            continue
        if not p.is_file():
            errors.append(f"Tracked file missing: {name}")
            continue
        if forbidden(name):
            errors.append(f"Forbidden runtime/private file: {name}")
        if p.suffix.lower() in TABULAR_SUFFIXES and name not in allowed_tabular:
            errors.append(f"Unapproved tabular data: {name}")
        raw = p.read_bytes()
        if MACHINE_PATH.search(raw):
            errors.append(f"Machine-specific path disclosure: {name}")
        if raw.startswith(b"SQLite format 3\0"):
            errors.append(f"SQLite content regardless of extension: {name}")
        for kind, pattern in SECRET_PATTERNS.items():
            if re.search(pattern, raw):
                errors.append(f"Potential secret ({kind}): {name}")
        scanned += 1
        try:
            if p.suffix == ".py":
                ast.parse(raw, filename=name)
                parsed["python"] += 1
            elif p.suffix == ".json":
                json.loads(raw)
                parsed["json"] += 1
            elif p.suffix == ".toml":
                tomllib.loads(raw.decode())
                parsed["toml"] += 1
            elif p.suffix in {".yaml", ".yml"}:
                yaml.load(raw, Loader=yaml.BaseLoader)
                parsed["yaml"] += 1
            elif p.suffix == ".ipynb":
                import nbformat
                nbformat.validate(nbformat.reads(raw.decode(), as_version=4))
                parsed["notebook"] += 1
        except Exception as exc:
            errors.append(f"Invalid structured file {name}: {type(exc).__name__}")
        if p.suffix == ".md":
            # Ignore fenced examples; validate actual relative Markdown links.
            text = re.sub(r"```.*?```", "", raw.decode(), flags=re.S)
            for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", text):
                target = target.strip().strip("<>")
                url = urlsplit(target)
                if url.scheme or url.netloc:
                    continue
                destination = (p.parent / unquote(url.path)).resolve() if url.path else p
                checked_links += 1
                if not destination.is_relative_to(ROOT) or not destination.exists():
                    errors.append(f"Broken/outside local link in {name}: {target}")
                elif url.fragment and destination.suffix == ".md":
                    if unquote(url.fragment) not in anchors(destination.read_text()):
                        errors.append(f"Broken heading link in {name}: {target}")

    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    if project["project"]["requires-python"] != ">=3.12,<3.13":
        errors.append("Project Python contract changed")
    for reqfile in ("requirements.txt", "requirements-dev.txt"):
        for line in (ROOT / reqfile).read_text().splitlines():
            if line and not line.startswith(("#", "-r ")) and not re.fullmatch(r"[A-Za-z0-9_.-]+==[A-Za-z0-9_.+-]+", line):
                errors.append(f"Unpinned/unsupported requirement in {reqfile}")
    streamlit = tomllib.loads((ROOT / ".streamlit/config.toml").read_text())
    if streamlit["browser"]["gatherUsageStats"] is not False or streamlit["server"]["maxUploadSize"] != 5:
        errors.append("Unexpected Streamlit telemetry/upload configuration")
    compose = yaml.safe_load((ROOT / "deployment/compose.yaml").read_text())
    if compose["services"]["churn"]["ports"] != ["127.0.0.1:8501:8501"]:
        errors.append("Compose must bind to loopback")
    workflow = yaml.load((ROOT / ".github/workflows/test.yml").read_text(), Loader=yaml.BaseLoader)
    if workflow["permissions"] != {"contents": "read"}:
        errors.append("CI permissions must remain read-only")
    if not {"push", "pull_request", "workflow_dispatch"} <= set(workflow["on"]):
        errors.append("Missing expected CI triggers")
    for job in workflow["jobs"].values():
        for step in job["steps"]:
            if "uses" in step and not re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40}", step["uses"]):
                errors.append("CI action must be pinned to a full commit")
            if step.get("uses", "").startswith("actions/setup-python@") and step["with"]["python-version"] != "3.12":
                errors.append("CI must use Python 3.12")

    probes = [".env", ".env.production", ".streamlit/secrets.toml", "database/customer.sqlite3",
              "customer.db", "tmp/customer.sqlite3-wal", "exports/scored.csv", "uploads/input.csv",
              "backups/copy.backup", "data/private/customers.csv", "data/raw/private.csv",
              "data/samples/private.csv", "reports/ci/result.json", ".venv/pyvenv.cfg",
              "mlruns/unreviewed/meta.yaml"]
    ignored = git("check-ignore", "--no-index", "--stdin", input_text="\n".join(probes) + "\n")
    for missing in sorted(set(probes) - set(ignored.stdout.splitlines())):
        errors.append(f"Ignore rule missing: {missing}")
    return {"status": "failed" if errors else "passed", "candidate_files": len(files),
            "preserved_files_verified": len(preserved), "secret_scan_files": scanned,
            "parsed": parsed, "internal_links_checked": checked_links,
            "ignore_probes": len(probes), "errors": errors,
            "scope": "Pattern/integrity/configuration checks; not a CVE audit or proof of absence of all secrets."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="Optional JSON report, normally reports/ci/repository-check.json")
    args = parser.parse_args()
    result = check()
    rendered = json.dumps(result, indent=2) + "\n"
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(rendered)
    print(rendered, end="")
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
