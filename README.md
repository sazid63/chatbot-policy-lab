# Chatbot Policy Lab

[![GitHub Actions](https://github.com/sazid63/chatbot-policy-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/sazid63/chatbot-policy-lab/actions/workflows/ci.yml)

## Recruiter walkthrough

**Protect the data boundary before generating an answer.** A public request receives a cited excerpt. A visitor requesting private material is denied before the evidence adapter is called. Unsupported answers abstain.

- **Evidence:** 13 automated tests and six verified outcomes. [Open the recorded results](results/reference.json).
- **Reproduce:** \`python -m policy_lab --check results/reference.json\`
- **Control tested:** The demonstration uses a deterministic FAQ adapter, not an LLM. It validates the authorization contract, not prompt-injection resistance.

\`\`\`text
Trusted identity + request → policy and catalog → evidence adapter → cited answer or abstention
\`\`\`

[View the cross-project proof matrix and run evidence](PORTFOLIO.md).

**Related projects:** [model-intake-scanner](https://github.com/sazid63/model-intake-scanner) · [restricted-task-agent](https://github.com/sazid63/restricted-task-agent).

An offline, deterministic FAQ reference showing where a chatbot should decide **whether it may read a document**. The demo uses six synthetic scenarios. There is no LLM, network request, model score, or security benchmark.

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

## Scope and limitations

This is a policy contract example, not a deployed chatbot or proof of security. Python objects are not a process isolation boundary. A real app must supply verified roles, validated catalog metadata, tenant/document authorization, and an evidence adapter behind an access-controlled service. This scope provides only role/classification policy and exact-topic lookup, not natural-language retrieval, metadata integrity checks, source accuracy checks, or user-level audit correlation. If excerpts are shown in a UI, render them as plain text, not HTML. Run the included read-only GitHub Actions workflow after publishing to exercise the same checks on Python 3.11 and 3.12.

Built with AI assistance. The committed fixtures and results document what was actually verified.
