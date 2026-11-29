# Native Node Lab

Node Lab displays the existing desktop companion, shared source, kept lessons, temporary context and assistant receipts as a native graph. Open it from the workspace sidebar, Window menu or receipt details. Constellation, Radial and Flow are alternate layouts of the same records; search, type filters, zoom and a selectable list support inspection.

Selecting a node shows its recorded status and available source details. Open the existing Assistant, Work together, Memory or local receipts screen through the inspector. The footer exposes the existing assistant activity and Stop control while work is running.

The graph is derived on demand from CompanionStore. Reading and filtering it make no model call and create no graph database. Request-local reference labels are scoped by provider, request and captured input/context. Repeated labels in Compare do not become one global identity. Historical records do not restore withdrawn lesson words or reuse a temporary record's changed content. Private Qwen context is excluded from external-lane projections.

The projection caps displayed nodes/edges and reports truncation. A periodic presentation refresh checks expiry; it does not infer new relationships. Layout, proximity, citations and graph size do not establish truth, importance, learning or permission. Placement, identity, appearance, evolution, persistence and routing remain in their existing owners.

Source: [projection](../desktop/Sources/ARCHiDesktop/CompanionGraph.swift), [view](../desktop/Sources/ARCHiDesktop/CompanionGraphView.swift), [store integration](../desktop/Sources/ARCHiDesktop/CompanionGraphWorkspace.swift). Included domain, controlled store and native presentation tests cover source/lesson freshness, provider separation, stopped callbacks, bounded geometry and navigation. Their inclusion does not qualify this export; see [validation](ALPHA_VALIDATION.md).

Node Lab is inspection and navigation. It does not execute arbitrary drawn edges, infer social relationships, import a whole vault or create an agent swarm. Full keyboard traversal, VoiceOver use and representative larger-record usefulness remain qualification work.

## Following evidence

Enter a query and enable **Follow links** to see up to six records. ARCHi ranks exact word matches by their rarity in the current filtered snapshot. It reserves three places for direct matches, follows recorded edges one hop, then fills available places from the remaining matches. Select a linked result to inspect the source, relationship, and destination. Turning the option off restores the existing substring search.

The comparison uses seven synthetic release questions, including a stale native pass, contradictory receipts, a skipped native run alongside a portable pass, an error, and missing evidence. The synthetic comparison uses a 4,096-token context window for each arm. The hosted Mac preloads Qwen before timing the trials. Each question runs against full records, keyword results, and linked results. The two compact modes share a six-record budget. Both the app and the benchmark call the same retrieval function.

On a Mac with a supported local Qwen model already installed in Ollama, run:

    ARCHI_RETRIEVAL_MODEL=qwen3:8b ARCHI_RETRIEVAL_REPORT="$TMPDIR/archi-retrieval.json" \
      swift test --package-path desktop --filter GraphRetrieval

The report records the model digest, selected records, exact citation and verdict scores, measured prompt/output tokens, and retrieval-through-answer latency. ERROR identifies an unsuccessful trial. Absent token counts mean unavailable accounting. A wrong verdict or citation remains visible as a failed trial. These questions exercise source selection in a small controlled corpus. Production recall and speed require a separate workload.

Each trial also records a deterministic receipt readback. It uses the synthetic register to check that the selected release and every matching native receipt are visible. A missing receipt or truncated register withholds qualification. An empty set, a skipped run, or an error yields UNVERIFIED. Disagreeing pass/fail receipts yield CONFLICT. The full-register check is outside the model timing. The two verdicts stay visible side by side. This checker applies to the synthetic build schema and gives ordinary Node Lab records no qualification authority.

### Qwen feed-forward compression trial

The Mac compression trial compares Qwen's published 0.6B Q8_0 checkpoint and a mixed-precision copy. It requantizes the gate, up, and down matrices in each feed-forward network to Q4_0. The builder reopens the GGUF and verifies every tensor against the expected bytes, every tensor shape and the metadata apart from the file-type label. Both arms use the original trained parameters with the same count. This experiment measures the effect of lowering weight precision. Amoussou et al. studied replacement of transformer blocks in a larger mixture-of-experts model. [Paper](https://arxiv.org/abs/2611.15250)

With Python 3.11+ and gguf 0.19.0, run `python script/qwen_compression/build_candidate.py ORIGINAL.gguf CANDIDATE.gguf`. The builder accepts the SHA-256 of [Qwen's original file](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/blob/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf). Allow space for both files and memory for the tokenizer tables. It publishes a new file after verification and prints a JSON receipt. A missing or different source, or an occupied destination, stops the conversion.

The Mac workflow creates two trial-only Ollama tags on an isolated runner. For a same-repository pull request touching this trial, include `[benchmark:ffn-q4]` in the PR description to run the paired benchmark. Each arm warms up, then answers the same seven synthetic receipt questions plus two repeats with the relevant evidence buried among 120 archive entries. Each call uses all source records, a 4,096-token context setting, the same typed response schema and a stable per-case request ID. The output includes exact citations, verdict, model digest, time to first response text, decode tokens/second and raw attempts. Only a correct verdict with the exact expected citations passes a case. The independent receipt grade stays separate. Ollama's loaded-model sizes are snapshots. The runner’s peak physical footprint is recorded when macOS exposes it through vmmap. Whole-system peak unified memory, multi-seed behavior and recovery training require separate measurements.

In the desktop app, expand **Evidence & cost** and open a completed local role call to see its timing. First response text includes the model identity check and prompt processing. Decode speed uses Ollama's output token count divided by its generation duration. Model selection and receipt admission continue through their existing owners.
