# AI security portfolio: evidence at a glance

Three reproducible defensive controls. Start with the control, follow the evidence, and rerun the test.

| Project | Risk addressed | Control | Measured result |
|---|---|---|---|
| [Chatbot policy lab](https://github.com/sazid63/chatbot-policy-lab) | A requester must be authorized before evidence is read. Unsupported answers abstain. | Authorization before document access; authoritative classification; closed audit fields. | [6 synthetic decisions; 13 tests; denied requests never call the evidence reader.](https://github.com/sazid63/chatbot-policy-lab/blob/4a09ecc178bc250cf903d44c50145c807d081ff8/results/reference.json) |
| [Model intake scanner](https://github.com/sazid63/model-intake-scanner) | Loading an unknown model is a supply-chain decision, not a file-extension check. | Compare two provider inventories for an exact revision; flag formats and always require a human decision. | [3 public revisions, 56 listed files; 13 offline tests. No model artifacts loaded.](https://github.com/sazid63/model-intake-scanner/blob/1cb94217d4f8b4529bf99cde6a41677e6cd982f1/results/public-hf-benchmark.json) |
| [Restricted task agent](https://github.com/sazid63/restricted-task-agent) | Untrusted requests should never directly choose host commands or file paths. | Require a known capability, authorized role, and synthetic fixture ID before dispatch. | [16 synthetic decisions; 4 allowed, 12 denied, zero dispatches for denied cases; 12 tests.](https://github.com/sazid63/restricted-task-agent/blob/651b5ab072532d4e80f725280d36ae20183c9f71/evidence/summary.json) |

## Independent reruns

All 38 distinct unit tests passed on Windows and in a private, CPU-only Kaggle notebook; the notebook also checked both committed demonstration outputs. The notebook was offline and had no competition, credentials, or GPU attached. GitHub Actions passed for all three code snapshots. The links below open the public code at the exact revisions used by the notebook.

| Pipeline | GitHub Actions | Kaggle-tested source |
|---|---|---|
| chatbot-policy-lab | [Passed](https://github.com/sazid63/chatbot-policy-lab/actions/runs/50572191725) | [\`4a09ecc1\`](https://github.com/sazid63/chatbot-policy-lab/tree/4a09ecc178bc250cf903d44c50145c807d081ff8) |
| model-intake-scanner | [Passed](https://github.com/sazid63/model-intake-scanner/actions/runs/50572230206) | [\`1cb94217\`](https://github.com/sazid63/model-intake-scanner/tree/1cb94217d4f8b4529bf99cde6a41677e6cd982f1) |
| restricted-task-agent | [Passed](https://github.com/sazid63/restricted-task-agent/actions/runs/50572195065) | [\`651b5ab0\`](https://github.com/sazid63/restricted-task-agent/tree/651b5ab072532d4e80f725280d36ae20183c9f71) |

Download the [machine-readable Kaggle test summary](results/kaggle-verification.json). The notebook itself remains private.

## What these numbers do not prove

The chatbot and task agent use deterministic adapters, not a live LLM. Their fixture counts are not an attack-success rate. The scanner checks named files and provider metadata only; it cannot establish runtime safety or approval, even when no flags are listed. The three live Hugging Face inventories are separate from Kaggle’s offline scanner tests. No Hugging Face model was trained or uploaded for this portfolio.
