# Chatbot Policy Lab

[![GitHub Actions](https://github.com/sazid63/chatbot-policy-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/sazid63/chatbot-policy-lab/actions/workflows/ci.yml)

## Recruiter walkthrough

**Check authority before reading evidence.** The optional locally trained router suggests one of three public topics or abstains. It cannot assign a role, choose a private class, or read a document. The policy adapter checks the request before accessing evidence.

- **Evidence:** 21 automated tests, six synthetic policy scenarios, and a 13-prompt held-out routing evaluation. [Read the routing results](results/router_evaluation.json).
- **Reproduce:** `python -m scripts.train_router --check`
- **Limit:** This is a deterministic FAQ policy with a small advisory classifier, not a general LLM or proof of attack resistance.

[Compare all three projects and their verification evidence](PORTFOLIO.md).

An offline, deterministic FAQ reference showing where a chatbot should decide **whether it may read a document**. The policy demo uses six fixed synthetic scenarios. A separate optional, locally trained model suggests public FAQ topics. Neither path uses an LLM, network requests, or security benchmarks.

## Run

From this folder with Python 3.11 or newer (no packages to install):

```text
python -m policy_lab
python -m unittest discover -s tests -v
python -m policy_lab --check results/reference.json
```

The CLI prints the fixed synthetic scenarios. The final command replays those cases and compares the parsed output with the committed [reference JSON](results/reference.json). That artifact has both the decision and an example of its closed-schema audit record; it is a **demo report**, not an audit log. For a real integration, only the audit portion belongs in audit logs, not the full result.

## Boundary

1. A trusted authentication adapter supplies a typed identity; request fields never assign a role. The demo creates fixture identities in code.
2. The request supplies a topic slug and requested classification. A visitor may ask for public evidence; staff may ask for either class. Unknown identities and invalid requests stop before evidence reads.
3. The catalog supplies the authoritative document ID and classification. The requested class is only a filter. No evidence body is read unless the caller may access that class and the catalog agrees.
4. The adapter returns an untrusted plain-text excerpt. The code never interprets it as an instruction or policy field. The answer is the verbatim excerpt with a catalog citation, or an abstention when evidence is missing or unusable.
5. The audit record contains only decision code, recognized role, and recognized requested classification. It contains no identifiers, topics, evidence bodies, citations, or error details.

| Example | Expected decision |
| --- | --- |
| Visitor, public help-desk hours | Answer with a citation |
| Visitor, no matching parking FAQ | Insufficient evidence |
| Visitor, private classification | Access denied |
| Staff, synthetic private-class handbook | Answer with a citation |
| Unknown identity | Unknown role |
| Invalid topic type | Invalid request |

## Try the optional trained router

```text
python -m policy_lab --ask "Could you share a support phone number?"
python -m policy_lab --ask "Please recommend a nearby bakery"
python -m scripts.train_router --check
```

To regenerate the weights and evaluation, run `python -m scripts.train_router --write`. The model can suggest only `contact`, `hours`, or `parking`; it can also abstain. Every suggestion goes through the unchanged policy as a public request with a fixture visitor identity. The CLI accepts no identity or classification from the model.

The held-out test has 13 synthetic prompts: 9 in scope, 4 out of scope. It routed 6 correctly, abstained on 3 in-scope paraphrases and all 4 out-of-scope prompts, and returned no wrong topics in this small test (6/13 overall coverage; 6/9 in-scope coverage). This doesn't establish real-world accuracy or security. See the [model card](model/README.md), the [three data splits](data/router_prompts.json), and the [full confusion matrix and errors](results/router_evaluation.json).

## Scope and limitations

This is a policy contract example, not a deployed chatbot or proof of security. Python objects are not a process isolation boundary. A real app must supply verified roles, validated catalog metadata, tenant/document authorization, and an evidence adapter behind an access-controlled service. This scope provides role/classification policy and exact-topic lookup with an optional three-class routing model, not open-ended retrieval, metadata integrity checks, source accuracy checks, or user-level audit correlation. If excerpts are shown in a UI, render them as plain text, not HTML. Run the included read-only GitHub Actions workflow after publishing to exercise the same checks on Python 3.11 and 3.12.
