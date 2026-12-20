# AI security portfolio: evidence at a glance

A recruiter can start with the findings, then follow the pinned code, audit records and tests. Built with AI assistance.

| Project | Control | Measured evidence |
|---|---|---|
| [Chatbot policy lab](https://github.com/sazid63/chatbot-policy-lab) | The model can suggest a public topic, not grant access. The policy independently checks before reading evidence. | [21 tests. On 13 held-out synthetic queries the router made 6 correct suggestions, abstained on 4 out-of-scope queries, and also missed 3 valid queries.](https://github.com/sazid63/chatbot-policy-lab/blob/c6a8b54dca0dc814e4add1d506ae4fc2ace94539/results/router_evaluation.json) |
| [Model intake scanner](https://github.com/sazid63/model-intake-scanner) | Compare two provider inventories for an exact revision without downloading or executing model files. The Markdown report explains what to review. | [18 tests; 3 pinned public Hugging Face revisions, 56 listed files and no automatic approval.](https://github.com/sazid63/model-intake-scanner/blob/1ad869dce10bcdcea6c675c4280f71f656728979/results/public-hf-benchmark.json) |
| [Restricted task agent](https://github.com/sazid63/restricted-task-agent) | Check each typed task before dispatch; independently reconcile the resulting audit rows and summary. | [21 tests; 16 fixture cases, 4 allowed, 12 denied, zero dispatches on denied cases.](https://github.com/sazid63/restricted-task-agent/blob/227a66d03bd1878f77442527291a3fb3ea641aee/evidence/summary.json) |

## Verified reruns

**60 distinct tests passed** on Windows, in GitHub Actions, and in version 3 of a private CPU-only Kaggle notebook. The notebook independently reproduced the FAQ training artifact and checked the policy demonstrations and agent audit. No competition or GPU was attached.

| Repo | GitHub Actions | Kaggle-tested code |
|---|---|---|
| chatbot-policy-lab | [Passed](https://github.com/sazid63/chatbot-policy-lab/actions/runs/50572857164) | [c6a8b54d](https://github.com/sazid63/chatbot-policy-lab/tree/c6a8b54dca0dc814e4add1d506ae4fc2ace94539) |
| model-intake-scanner | [Passed](https://github.com/sazid63/model-intake-scanner/actions/runs/50572846698) | [1ad869dc](https://github.com/sazid63/model-intake-scanner/tree/1ad869dce10bcdcea6c675c4280f71f656728979) |
| restricted-task-agent | [Passed](https://github.com/sazid63/restricted-task-agent/actions/runs/50572850168) | [227a66d0](https://github.com/sazid63/restricted-task-agent/tree/227a66d03bd1878f77442527291a3fb3ea641aee) |

[Download the sanitized Kaggle verification summary](results/kaggle-verification-v3.json). [Earlier 38-test baseline](results/kaggle-verification.json).

## What the results do not prove

The optional FAQ router is a tiny local model trained on synthetic data, not a language model or security classifier. Its observed coverage is 6/13; it is not calibrated on real traffic. The scanner inspects provider metadata only and never grants a safety verdict. The task lab exposes fixed in-memory capabilities, no shell or real files. Its audit verifier demonstrates consistency of the supplied evidence, not authenticity or tamper resistance. These are not attack-success rates.
