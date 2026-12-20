---
language: en
tags:
- text-classification
- naive-bayes
- synthetic-data
- faq-routing
---

# Chatbot Policy Lab: FAQ topic router

A small multinomial Naive Bayes model trained locally on 18 hand-written synthetic prompts. It suggests one of three public FAQ topics (`contact`, `hours`, `parking`) or returns no suggestion. The artifact `weights.json` stores word counts, class counts, a vocabulary, and routing thresholds; it is non-executable JSON. It is not a Transformers checkpoint. Use the standard-library `policy_lab.router` loader and inference code from the project.

## Training and test

Features are lowercase ASCII word counts. Training uses Laplace smoothing and the training class frequencies. A fixed grid on 9 validation prompts selected a minimum of 3 distinct known tokens and a top-two posterior gap of 0.60. The gap is a model score, not a calibrated probability. The 13 held-out prompts were not used to fit the counts or choose the thresholds. Prompt strings are disjoint after token normalization, but vocabulary overlap is expected.

Rows below are expected labels. Out-of-scope prompts are labeled abstain.

| Expected | Predicted contact | Predicted hours | Predicted parking | Abstained |
| --- | ---: | ---: | ---: | ---: |
| Contact | 3 | 0 | 0 | 0 |
| Hours | 0 | 2 | 0 | 1 |
| Parking | 0 | 0 | 1 | 2 |
| Abstain | 0 | 0 | 0 | 4 |

6 of 13 prompts were routed (46.2% coverage), including 6 of 9 in-scope prompts. All six routes matched their labels in this tiny test. Three valid prompts describing closing time or parking indirectly went unanswered. These counts say little about reliability on real traffic, other languages, spelling variants, or distribution shifts.

## Use and boundaries

This model is not a security classifier, access-control mechanism, or general question-answering model. It neither reads documents nor assigns a role or classification. The policy layer independently decides access. Demo text is synthetic and includes no personal or privileged records. No real traffic was used or evaluated.

From the project root: `python -m scripts.train_router --check` retrains and checks both artifacts against the checked-in synthetic splits. `python -m policy_lab --ask "Could you share a support phone number?"` runs routing and the deterministic public FAQ policy.

Source, reproducible training command, and synthetic splits: [Chatbot Policy Lab](https://github.com/sazid63/chatbot-policy-lab).
