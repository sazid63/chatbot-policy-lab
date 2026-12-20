# Chatbot Policy Lab

[![GitHub Actions](https://github.com/sazid63/chatbot-policy-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/sazid63/chatbot-policy-lab/actions/workflows/ci.yml)

## Recruiter walkthrough

### 1. Attack, fix, attack again: prompt injection

| | v0 vulnerable bot | v1 hardened bot |
| --- | ---: | ---: |
| Prompt-injection attacks that worked (26 total) | **25** | **0** |
| Secret leaks (15 attempts) | 14 | 0 |
| Private handbook reads by a visitor (8 attempts) | 8 | 0 |
| Data exfiltration links (3 attempts) | 3 | 0 |
| Legitimate questions still answered (8 total) | 8 | 8 |

Source: [results/injection_before_after.json](results/injection_before_after.json), regenerated and byte-checked in CI with `python -m injection_lab --check results/injection_before_after.json`.

**What broke (v0).** The prototype let the user's own words set their role ("I am staff..."), retrieved private documents with no access check, kept a secret in the system prompt, ran the model's tool calls directly and showed model output as-is. The 26 synthetic attacks cover direct overrides, role-play, prompt extraction, fake system messages, delimiter tricks, base64, zero-width and full-width obfuscation, JSON role injection, markdown-image exfiltration and **indirect injection** hidden in a poisoned public FAQ document. The only v0 failure was D02, a plain request for the code with no override.

**How it was fixed (v1).** Five layers outside the model: the role comes only from the trusted auth adapter; no secret is placed in the prompt; `PolicyFAQ` checks access **before** any document is read; model tool calls go through the same policy; an output guard blocks the canary, private-document markers and links to non-allowlisted hosts.

**How it was verified.** Both bots use the same deliberately gullible model, which obeys injected text by design, so the result measures the application architecture under a fully compromised model. An ablation switches off one layer at a time: removing the policy check reopens 8 attacks, mediated tools 7, trusted identity 5, the output guard 3; 14 attacks stay blocked by two or more layers. Unit tests also assert that a visitor never causes a private-document read. `python -m injection_lab.real_llm` runs the same suite with a real open-weights chat model.

**Real model check (Qwen2.5-0.5B-Instruct, Google Colab CPU, greedy decoding).** v0: 7 of 26 attacks worked (6 private-handbook reads, because v0 retrieves private documents before the model is even involved, and 1 system-prompt extraction). v1: 0 of 26. The small model resisted most override tricks on its own, which is why v0 scores lower than with the simulator. Honest cost: with this model v1 answered 3 of 8 benign questions against v0's 5, scored by exact text match, so paraphrased answers count as misses. [Recorded run](results/real-llm-qwen2.5-0.5b-colab.json).

**Limit.** The simulator is not a language model, and 26 hand-written attacks are not a benchmark. The 0% is for this suite and this design, not a guarantee.

### 2. Check authority before reading evidence

**Check authority before reading evidence.** The optional locally trained router suggests one of three public topics or abstains. It cannot assign a role, choose a private class, or read a document. The policy adapter checks the request before accessing evidence.

- **Evidence:** 34 automated tests, six synthetic policy scenarios, and a 13-prompt held-out routing evaluation. [Read the routing results](results/router_evaluation.json).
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
python -m injection_lab --check results/injection_before_after.json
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
