# ARCHi BDH / Q2E research review — 17 December 2026

Patrick “pH” Hampton · isolated research candidate, not native release or model installation.

## Source audit

- Main `ffee7ea9e77632de7cb13d816bff85dc498d9c1a` does not contain HamptonNumericalDynamics or HamptonQ2EController. Central Seed inspection `7e8aa6488cce698fdb4d36d4435df1f4b0fd8dac` contains both, including the shared native HamptonApproachNumericalPolicy and a read-only SeedRecordInspector. The independently developed live Seed branch `2d38af6c63daf46fed49d77ef507861bb40ac446` has a schema-v1 projection that explicitly says neural.available=false. Neither branch proves a joined installed app; no QiTrace-named files appeared in these trees. Do not merge branches merely to make a feature list.
- Central Seed inspector shows recorded model assay projections and valid document Q2E decisions; it does not show arbitrary neuron weights. Existing GGUF task-reader/representation research is also present. The experiment records its own synthetic research scope, not a valid native model invocation receipt. No UI injection, background run, canonical memory, native receipt forgery or profile write.
- Prior Hampton-Evidence-Review (16 Dec) identifies the following evidence: consensus hurt specialized predictors (excess MSE .139510 vs .064530); same-gain controls removed apparent benefits elsewhere; low-visibility verifier coupling increment +.184 pp over diagonal-only in a synthetic reward model; context recall helped unchanged tasks (+14.84 pp) and hurt changed ones (-15.36 pp). QiTrace's global/contextual feedback effects (-.36/+ .39 pp) in 120 paired generated battle seeds had intervals crossing zero. No established four-model paired local Qwen improvement. These are different experiments, not pooled evidence. Seed Neural Research records a small-network recorder prototype not wired into CompanionStore.
- Official Pathway BDH tree `400e1d23a1f3680297383c2f58b3ec420fa3a2fede`, bdh.py blob `4cfff79df97fa6faafb33bf20739a027edd8f360`: shared encoder/decoder, ReLU sparse activations, Q=K RoPE, strict lower-triangle scores without softmax. For rotated q, output at t equals q_t times sum of outer products of prior rotated keys and values. Actual dense implementation recomputes context; generate calls forward on growing prefix. No persistent weight mutation or recurrent cache between calls. The runner computes a measured *equivalent prefix matrix* from actual Q/V tensors, not an allocated persistent synapse.
- Community MLX port tree `6c53bce2d2f671fc4208c30f9344a5310684d62f`, mlx/bdh_mlx.py blob `42096cfe4c52a3e66d3ee0404d8cb0054450cc3`: analogous dense mask; extra unused lm_gate; freqs registration and checkpoint matching need checking. Do not accept the README's exact parity or speed claims without common-tensor forward, gradient, frozen-frequency and parameter-count checks. MLX/Metal not run here. Do not execute its default trainer (external dataset).

## Six conditions (new research domain adapter, not production controller)

| ID | Model | Inference policy |
|---|---|---|
| E01 | Tiny trained Transformer | Full 8-demo prefix |
| E02 | Same frozen Transformer | Native Q2E numerical policy chooses bounded prefix/retrieval lane |
| E03 | Official tiny trained BDH | Full 8-demo prefix, original attention |
| E04 | Same BDH checkpoint | Zero attention output; destructive no-context ablation, not an independent trained architecture |
| E05 | Same frozen BDH | Q2E chooses prefix/retrieval lane, thereby changing which prefix state forms |
| E06 | Same frozen BDH | E05 plus context-keyed replay of previously visible four A demonstrations on return (external memory intervention) |

The task is synthetic episodic key/value recall with fresh random permutations; train checkpoints from scratch with identical data stream/optimizer budget, small architecture-specific parameter counts reported. Each seed shares its checkpoint among corresponding treatments. Split seed offsets are disjoint, and test answers never update policies. Calibration uses deterministic initial exploration followed by a greedy policy; the test repeats the pre-calibration held-out probes after calibration without giving their answers to the controller. Transfer tests longer prefixes. Retention replaces old A context with new B demonstrations; E06 is permitted to replay a bounded subset of the already visible A examples. Reset presents query only to all conditions. E06 is intentionally an external-memory intervention and its extra information access is reported; do not interpret its advantage as superior synaptic retention. Fixed retain/expand/repair diagnostics on both base models control for simple retrieval (repair uses the query key, not the hidden answer).

Native bridge compiles the exact existing HamptonApproachNumericalPolicy declaration and HamptonNumericalDynamics.swift from the checkout. Every update is checked against the existing Python numerics with the pinned v1 constants. It uses the native shared numerical policy, **not** the full document/reading/ARC3 decision wrappers or their domain-specific evidence receipts. New bounded actuator maps retain to recent four, expand to eight, repair to key-prioritized four; the clipped coupled adjustment is external policy state, not a weight tensor. The lane mapping and bounds are experimental design choices. These runs test the full policy intervention; to isolate *cross-link* benefit, add diagonal-only and gain-matched outcome-replay comparisons before claiming causation. The native policy is never installed in the live app.

Output JSON includes split/seed/condition, correctness, per-seed pre/post improvement, transfer/retention/reset gaps, paired between-condition accuracy differences, maximum quotient step, trained tensor hashes and L2 delta, frozen inference parameter hash, prefix matrix norm, sparsity, attention output norm, input tokens, instrumented forward time and controller wall time (including bridge/parity overhead). Training time/parameter count and whole-process peak RSS are separate. Prefix observables are the last recurrent layer only; no actual parameter mutation during inference is allowed. Runtime GPU, energy, per-condition RSS and Qwen hidden tensors are unavailable and not invented. Four seeds is a feasibility pilot, not statistical proof. Use matched parameter and token budgets and more seeds before scaling claims.

## Local invocation (no downloads/install)

Requires existing Apple Silicon Mac, Swift compiler, Python 3.11+, NumPy and compatible already-installed PyTorch. Existing official bdh.py must match the reviewed Git blob; no package installations, checkpoint downloads or network calls. From the ARCHi root:

    cd research/representation
    PYTHONPATH=. python -m unittest discover -s tests -v
    PYTHONPATH=. python -m archi_repe.bdh_experiment --bdh /path/to/existing/bdh.py --output /tmp/archi-bdh-pilot.json --seeds 4 --steps 300 --cases 32

Do not overwrite existing run files. Use a fresh output path outside a profile. CPU-only pilot; native Swift bridge and PyTorch model runs are currently **unverified**. The tested Python numerical and exclusive-causal equivalence checks passed 5/5 on Linux; this is not a BDH model result. No Mac shell, Swift, PyTorch, MLX or loopback Ollama was available in the review session. The Mac-only runner exits before model import on non-Mac hosts.

Qwen should remain a supplemental within-model controller experiment using the same prompt/token budget, local tags/digests, and actual held-out exact answers; do not compare billions of pretrained parameters to freshly trained tiny synthetic learners as equal architectures. Existing Qwen models were not started, fetched, or altered. The branch contains no provider call. Native Seed and QiTrace production attachment is deferred until the recorder owner, native compilation, context binding and permission/withdrawal gates are verified. These JSON rows are research events, not native Seed telemetry.

References: https://github.com/pathwaycom/bdh ; https://github.com/severian42/bdh ; https://arxiv.org/abs/2509.26507 ; docs/native-q2e-control.md ; Hampton-Evidence-Review.md and ARCHi_Seed_Neural_Research.md (user library).
