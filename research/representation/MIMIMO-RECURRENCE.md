# MiMiMo-inspired recurrence qualification in ARCHi

Research-only contract; no native installation, runtime backend, model pull or workflow invocation.
Source base: BDH/Q2E research pilot, which inherits the centralized Seed inspector.

## Scientific boundary

[Zeng et al., arXiv:2612.13385](https://arxiv.org/abs/2612.13385) compare a trained unlooped MoE checkpoint with three recurrence arrangements and depth upcycling. Their strongest loop shares experts but not all components; the fine-tuning and architecture differ from an inference-only experiment. This contract tests fully-tied **frozen** recurrence and is not a reproduction of MiMiMo.

The GGUF worker observes selected l_out residuals but does not reschedule model layers. The existing Torch adapter excludes quantized, cache-bearing or arbitrary custom runtimes. The local Ollama transport cannot qualify layer traversal merely by issuing a second text request. None of these components is silently substituted for a recurrent executor.

## Six conditions

Freeze three distinct equal-width windows (early, middle, late) on development data for each eligible model. Here retain/expand/repair are newly authored experimental lane-to-window mappings, not the meanings of the native document/ARC adapters. All comparisons use identical model bytes and task budgets.

- C0: once through every layer.
- C1: twice through each layer in the middle window before moving to the next.
- C2: repeat the whole middle window once.
- C3: repeat one whole window once; choose its location using attributed Q2E calibration state.
- C4: middle window; repeat only if a calibrated first-traversal boundary score is below a frozen threshold.
- C5: Q2E-selected window and the same qualified stopping rule.

C3/C2 match extra layer count; C5/C4 compare the proposed joint action of window selection and coupling. Qualify the boundary score for each window, using development-only data. Compare full coupling against diagonal and zero adjustment with the same QD state, plus a non-Q2E window-selection baseline and gain-matched control. Without these diagnostic controls, differences cannot isolate signed coupling. No held-out answer is used for deciding the window, early stopping or Q2E updates. Unknown evidence supplies no update. The actual native numerical bridge already lives in bdh_experiment.py; reference_update is for parity checks and unit tests only.

## Runtime qualification

Use a Mac-connected session and the actual authored checkout with a clean research state. Read-only inventory: uname -m, sw_vers, git rev-parse HEAD, git status --short, ollama list, ollama ps, and loopback /api/version. Resolve exact model manifests/blobs, architecture, quantization, tokenizer and template; do not pull, convert, duplicate or unload models. Stop if inaccessible or unsupported.

For a supported backend, implement an opt-in executor that receives the schedule and calls actual sublayers, records independent execution order and measures residual norms; first validate against the normal forward with cache disabled. For adaptive arms, execute the prefix and initial block first; then measure the qualified boundary score, decide once, and continue the exact suffix without restarting the prefix. Recompute full prefix for subsequent generated tokens for the first qualification, accounting for every position and layer actually processed. For cache-enabled optimization, prove separate pass-slot KV and recurrent-state identities and correct position/mask use before testing; the current contract rejects that mode. Qwen hybrid blocks require architecture-specific state validation. Keep all source/model weights read-only and compute actual tensor-byte digests before and after the paired trial, not merely an unchanged model tag. Native parity bridge must pass on the Mac before calling an arm native Q2E. Fixture receipts are not backend observations.

## Trial plan and accounting

Freeze 48 distinct paired pilot items per model/arm: 12 A adaptation, 12 A held-out, 12 B adaptation, six matched fresh A-return, six C transfer. Randomize arm order, freeze prompt/decoding/token budgets and repetitions; preserve identical scorer and calibration opportunities. Freeze controller during evaluation. Gate on exact-scored held-out answers; report paired contrasts and intervals at independent seed/task-family level. This is feasibility only. Count abstentions and failures. Expand with authentic benchmark assets only if available locally and already authorized.

Record raw correct/incorrect, probability provenance, confidence coverage, Brier/ECE, initial vs return accuracy, transfer accuracy, numerical bounds/rejections, residual norms and norm drift per execution, per-stage layer-token executions, generated tokens, load/prefill/decode and monotonic end-to-end time. Record Mac peak process physical footprint and system unified-memory pressure separately, measured GPU/CPU counters where supported, and joules only from actual approved instrumentation. No-cache recomputation is deliberately expensive; never describe layer-token count as measured FLOPs. Sum costs of unsuccessful tasks into compute per success; undefined when no successes or measurements missing. Compare accuracy at equal realized budget as well as natural budget. For a production candidate, require baseline execution equivalence, validated state identity, review of exact backend revision and a separately authorized native integration.

Use existing journal ownership and central Seed inspection for eventual read-only presentation. Preserve request ID, model/source digests, task and split, controller state and actual delta, selected/observed schedule, verifier and measurement origins as QiTrace-style provenance. Do not manufacture native invocation receipts or display fixture events as measured model internals.

## Test scope

From research/representation:
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

Twenty-one checks passed in the Linux source-review environment (five existing BDH checks, ten existing Recirculation checks and six recurrence contract checks). No real Qwen inference, Swift compilation, GPU telemetry or model hash verification occurred. The backend and native receipt/UI connection remain missing. The module provides schedule, policy-bridge and observation validation primitives only.

## Reconciliation with Recirculation

The already-authored Recirculation source and tests are now retained beside this contract in the same ARCHi representation research tree. They implement norm-mixed same-token replay with first-pass output logits, whereas MiMiMo-inspired depth looping consumes the final repeated-block output. The two have distinct cache/readout semantics and must not be pooled. Both use the existing BDH numerical bridge; Recirculation maps the most recent coupled adjustment to a mixing coefficient, while the window contract accumulates bounded adjustments as in the BDH pilot. These are experimental domain actuators, not interchangeable native policies. No model backend or native UI owner was added.
