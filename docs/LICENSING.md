# Licensing and provenance review

Reviewed on 14 December 2026. This records notices and provenance in the supplied
release; it introduces no new license and does not certify contributor ownership.

| Material | Evidence and handling |
|---|---|
| Code and documentation | The audited release already declares MIT, copyright 2026 Churn Studio contributors. [LICENSE](../LICENSE) is preserved unchanged. |
| IBM source CSV | The upstream repository declares Apache-2.0. Preserve [IBM-LICENSE](../data/IBM-LICENSE), [provenance and checksum](../data/provenance.json). |
| Sample/reference/background CSVs | Derived from the public IBM sample; retain its provenance and notices. |
| Trained pipelines and SHAP | Produced by this project's training/explanation workflow. No separately downloaded pretrained weights were found. No new, separate weights license is asserted; preserve project and dataset attribution. |
| MLflow records, notebook and reports | Project-generated artifacts based on that benchmark; retain IBM attribution. |
| Python and Actions dependencies | Distributed by their maintainers under their own terms; the project MIT license does not relicense them. Dependency binaries are not bundled. |

Sources checked:

- [IBM repository](https://github.com/IBM/telco-customer-churn-on-icp4d)
- [IBM license](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/LICENSE)

The source repository is archived upstream. Its repository license is the provenance
basis used here; no separate data-specific license was discovered in the supplied
release. Contributor ownership and every downstream use are not independently
established. Resolve any contrary ownership information before publication.
