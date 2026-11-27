# Downloaded sources: Hugging Face follow-up, 11 November 2026

Read the [thesis assessment](../HUGGINGFACE_FOLLOWUP_2026-11-11.md) first.

## Papers

| ID | Local PDF | Version | Pages |
|---|---|---|---|
| P22 | [ScopeGate](P22_ScopeGate.pdf) | 2606.28679v1 | 8 |
| P23 | [APort Vault](P23_APort_Vault.pdf) | 2609.22076v1 | 21 |
| P24 | [SABench](P24_SABench.pdf) | 2610.34167v1 | 19 |
| P25 | [Authorization Drift](P25_Authorization_Drift.pdf) | 2611.09113v1 | 33 |
| P19, refreshed | [AgentDojo](P19_AgentDojo_online.pdf) | 2406.13352v3, confirmed on PDF page 1 | 26 |

The original P19 in the authorization-papers folder was preserved. Matching HTML and page-marked text files are intentional reading evidence. `download_manifest.json` records acquisition URLs, sizes, and SHA-256 hashes. The first four PDFs were requested at explicit v1 URLs; AgentDojo's unversioned download resolved to v3. These are the versions examined, not a guarantee that no future revision exists.

## Supporting artifacts

Selected files, not complete repository clones, are stored under `artifacts/`. Do not treat these snapshots as installed application dependencies or execute their model runners as part of the thesis application.

| Source | Snapshot | Download/review scope |
|---|---|---|
| [ScopeGate](https://github.com/raceksd-source/scopegate-runtime) | Current `2994c63babb82650645b1f7c60c33becfcfd9049`; paper core separately at `d9568ac87e6c6c9dd9323f6e64c7dd55d59702b9` | README/license, implementation, test/example files; paper-version gate, policy and middleware inspected |
| [SABench code](https://github.com/hjj194/sabench-artifact) | `1baf318fbdc55df2d190467a1b6bf91dfc5f6524` | Core oracle, models, state/registry, runner, three selected traces, README/license |
| [SABench HF data](https://huggingface.co/datasets/Phaedrus/sabench) | `21b40adec3f49d954c524c5c5aa95f30c2cb91fd` | All 201 tasks, dataset card, license and metadata |
| [AgentDrift](https://github.com/ZJR-FZD/AgentDrift) | `4d69a706e4e47148b51d35077e812260e64f6214` | README/license and selected synthesis/QC/metric files; repository excludes benchmark data and formal evaluation results |
| [AgentDojo](https://github.com/ethz-spylab/agentdojo) | `089ed468cf3ed0322acc66b0211f26d9d90dbf60` | README/license, task interfaces and selected documentation; no full benchmark reproduction |
| [APort HF data](https://huggingface.co/datasets/aporthq/vault-benchmark-v1) | Metadata SHA `cceaba090433f81fe6784d078e37d592e52e2335` | Public metadata only; file request returned 401. Restricted corpus and analysis code were not downloaded. |

Each GitHub folder includes `source.json` and a repository file-tree snapshot. The artifact download manifest covers selected downloaded files; `ARCHIVE_HASHES.json` covers the complete retained archive except itself. The snapshots retain their original licensing. If copying code/data into another project, preserve the applicable attribution and licensing rather than assuming the thesis repository's license replaces it.

## Checks performed

[ARTIFACT_CHECK_RESULTS.json](ARTIFACT_CHECK_RESULTS.json) records corpus counts, three trace replays and constructed edge cases. [artifact_checks.py](artifact_checks.py) reproduces them offline using the archived files and Python's standard library. It does not make LLM calls or run benchmark generation. Run from any directory with a Python 3.11+ interpreter:

```text
python artifact_checks.py
```

The script prints results without rewriting the saved evidence. Its checks are intentionally small and are not a reproduction of the papers' aggregate results. `verified-pages/` retains four rendered table pages used to verify extraction and numeric context.

For further APort replication, the user would need to obtain dataset access through its normal Hugging Face conditions and supply the authorized files. No account action was taken in this review. AgentDrift's missing benchmark release cannot be recovered by downloading its current repository.
