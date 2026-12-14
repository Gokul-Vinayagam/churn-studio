# Reports and evidence

Measured evaluations, CV results, experiment exports, plots, data-quality reports
and compact historical audit JSON remain unchanged from the audited release.

Temporary server/install/training logs, historical JUnit/coverage XML and the old
runtime freeze are omitted from this repository copy. They remain in the preserved
`Churn-Studio-Final.zip`. Historical audit references to those files refer to that
archive, not a new execution. No historical result has been relabeled as current.

New runs write reproducible evidence beneath ignored `reports/ci/`. CI uploads those
explicit check/coverage results. Never place customer exports in this directory.

Publication preparation normalizes machine-specific paths in the historical audit
inventory/startup reports and experiment CSV only. Metrics are unchanged; original
bytes remain in the audited ZIP. See [publication notes](../docs/PUBLICATION.md).
