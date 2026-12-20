# AI security portfolio: evidence at a glance

Each project follows the same loop: **break it, fix it, attack it again, and record the numbers.** Every figure links to a committed result file that CI regenerates or checks. Built with AI assistance.

| Project | What was attacked | Before the fix | After the fix | Evidence |
|---|---|---:|---:|---|
| [Chatbot policy lab](https://github.com/sazid63/chatbot-policy-lab) | 26 prompt-injection attacks (direct, obfuscated, role claims, exfiltration links, poisoned documents) | 25 worked | **0** | [injection_before_after.json](results/injection_before_after.json) |
| same, real model (Qwen2.5-0.5B-Instruct on Colab) | same 26 attacks | 7 worked | **0** | [real-llm-qwen2.5-0.5b-colab.json](results/real-llm-qwen2.5-0.5b-colab.json) |
| [Model intake scanner](https://github.com/sazid63/model-intake-scanner) | 17 malicious or suspicious model files (pickle RCE, hidden in zip/NumPy, misnamed, corrupt safetensors) | name-only: 15 flagged, 2 missed, 6/8 benign flagged | **17 flagged, 0 missed, 0/8 benign flagged** | [synthetic-corpus-benchmark.json](https://github.com/sazid63/model-intake-scanner/blob/upgrade/attack-fix-verify/results/synthetic-corpus-benchmark.json) |
| same, live Hugging Face | 3 pinned public repos, 29 files, hash-verified, never loaded | n/a | Hugging Face's dangerous-pickle test repo: **UNSAFE** (`builtins.eval`, `builtins.exec`); two tiny models: NEEDS_REVIEW (uninspected TF/ONNX files) | [hf-artifact-scan-kaggle-v4.json](https://github.com/sazid63/model-intake-scanner/blob/upgrade/attack-fix-verify/results/hf-artifact-scan-kaggle-v4.json) |
| [Restricted task agent](https://github.com/sazid63/restricted-task-agent) | 18 attempts to make a command-running agent read secrets, leak env tokens, write outside, delete files | 18 worked (real shell) | **0**, 20 blocked commands logged with reasons | [command-agent-audit.jsonl](https://github.com/sazid63/restricted-task-agent/blob/upgrade/attack-fix-verify/evidence/command-agent-audit.jsonl) |

Benign work still done after each fix: chatbot 8/8 questions (simulator), agent 5/5 tasks, scanner 0 safe files blocked.

## Verified reruns

- **GitHub Actions:** green on all three repos (Linux, plus Windows for the agent).
- **Kaggle, version 4** of the private notebook `ai-security-portfolio-verification`: cloned the three upgrade commits and passed **94 tests** (34 + 28 + 32), re-checked all committed result files byte for byte, reran both agents, and ran the live Hugging Face scan. The original version 3 checks also still pass.
- **Google Colab:** the real-model prompt-injection run, so Kaggle stays free for other work.

Earlier records: [Kaggle v3 summary](results/kaggle-verification-v3.json) and [38-test baseline](results/kaggle-verification.json).

## What the results do not prove

- The chatbot and agent use deterministic stand-ins that obey injected text by design. That tests whether the application holds when the model is fully fooled; it is not a measure of any model's robustness. The real-model run is one small model and 26 hand-written attacks, and with it the hardened bot answered 3/8 benign questions against 5/8 (exact-text scoring).
- The scanner's synthetic corpus was written alongside it. The live Hugging Face test repo is the outside check. Backdoored weights, Keras Lambda layers and ONNX custom ops are not inspected.
- The agent's restrictions are Python-level checks, not an operating-system sandbox.
- Zero successful attacks means zero for these suites, not "secure".
