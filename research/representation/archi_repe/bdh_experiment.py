"""Opt-in ARCHi research: synthetic episodic recall, no provider/profile access."""
import argparse
import hashlib
import importlib.util
import json
import math
import platform
import random
import resource
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
from .numerics import bounded_quotient_candidate, intelligence_force, couple_effective_delta

LANES = ("retain", "expand", "repair")
M = np.array([[.5, -.125, 0], [-.125, .5, 0], [0, 0, .5]])
CONDITIONS = ("E01", "E02", "E03", "E04", "E05", "E06")
OFFICIAL_BLOB = "4cfff79df97fa6faafb33bf20739a027edd8f360"
ROOT = Path(__file__).resolve().parents[3]


def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def reference_update(q, lane, useful):
    """Use ARCHi's existing Python numerical core; parity oracle for native bridge."""
    q = np.array(q, dtype=float)
    index = LANES.index(lane)
    target = q.copy()
    target[index] = float(useful)
    innovation = np.zeros(3)
    innovation[index] = target[index]
    error = np.zeros(3)
    error[index] = q[index]
    force = intelligence_force(q, target, np.eye(3), np.eye(3), gain=.25)
    candidate = bounded_quotient_candidate(q, innovation + force, np.eye(3), error,
        learning_rate=.25, delta_max=.125, target=target, potential_matrix=np.eye(3),
        max_backtracks=12)
    coupling = couple_effective_delta(candidate.effective_delta, M, spectral_norm_bound=.625)
    return dict(candidate=candidate.candidate.tolist(), delta=candidate.effective_delta.tolist(),
                coupled=coupling.destination_delta.tolist())


class NativePolicy:
    """Compile the existing pure Swift policy unchanged, without the app or profile."""
    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="archi-bdh-")
        tmp = Path(self.tmp.name)
        desktop = ROOT / "desktop/Sources/ARCHiDesktop"
        controller = (desktop / "HamptonQ2EController.swift").read_text()
        # Extract exact declarations, not a hand-written Swift approximation.
        start = controller.index("enum HamptonQ2ELane:")
        end = controller.index("struct HamptonQ2EStrategyEvidence:", start)
        policy = controller[start:end]
        (tmp / "Policy.swift").write_text("import Foundation\n" + policy)
        (tmp / "main.swift").write_text("""
import Foundation
struct Input: Decodable { let q: [Double]; let lane: HamptonQ2ELane; let useful: Bool }
struct Output: Encodable { let candidate: [Double]; let delta: [Double]; let coupled: [Double] }
while let line = readLine() {
    do {
        let x = try JSONDecoder().decode(Input.self, from: Data(line.utf8))
        let r = try HamptonApproachNumericalPolicy.update(coordinates: ["retain","expand","repair"],
            previous: x.q, lane: x.lane, useful: x.useful)
        let out = Output(candidate: r.candidate.candidate, delta: r.candidate.effectiveDelta,
                         coupled: r.coupling.destinationDelta)
        print(String(decoding: try JSONEncoder().encode(out), as: UTF8.self))
        fflush(stdout)
    } catch { fputs("invalid research input\\n", stderr); exit(1) }
}
""")
        self.binary = tmp / "policy"
        subprocess.run(["swiftc", "-swift-version", "5", str(desktop / "HamptonNumericalDynamics.swift"),
            str(tmp / "Policy.swift"), str(tmp / "main.swift"), "-o", str(self.binary)], check=True, timeout=120)
        self.proc = subprocess.Popen([str(self.binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    text=True, bufsize=1)
        return self

    def __exit__(self, *args):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=5)
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait()
            self.tmp.cleanup()

    def update(self, q, lane, useful):
        self.proc.stdin.write(json.dumps(dict(q=q, lane=lane, useful=bool(useful))) + "\n")
        self.proc.stdin.flush()
        result = json.loads(self.proc.stdout.readline())
        reference = reference_update(q, lane, useful)
        for key in reference:
            np.testing.assert_allclose(result[key], reference[key], atol=1e-12, rtol=0)
        return result


def choose(q, z):
    # New experimental domain-owned actuator; NOT native document/ARC precedence.
    return LANES[max(range(3), key=lambda i: (min(1, max(0, q[i] + z[i])), -i))]


def episode(rng, length=8):
    mapping = list(range(8, 16))
    rng.shuffle(mapping)
    keys = list(range(8))
    rng.shuffle(keys)
    examples = [(k, mapping[k]) for k in keys]
    for _ in range(max(0, length - 8)):
        k = rng.randrange(8)
        examples.append((k, mapping[k]))
    query = rng.randrange(8)
    return examples[:length], query, mapping[query]


def tokens(examples, query, lane):
    # Each lane has the same maximum 8 demonstrations. Repair is query-key
    # retrieval; no hidden answer or test feedback is used.
    if lane == "retain":
        support = examples[-4:]
    elif lane == "expand":
        support = examples[-8:]
    elif lane == "repair":
        support = sorted(examples, key=lambda pair: pair[0] == query)[-4:]
    else:
        raise ValueError(lane)
    return [v for pair in support for v in pair] + [query]


def dense_and_state(q, v):
    """Exclusive causal linear attention equivalence, independent of training."""
    dense = np.tril(q @ q.T, k=-1) @ v
    state = np.zeros((q.shape[1], v.shape[1]))
    recurrent = []
    for k, x in zip(q, v):
        recurrent.append(k @ state)
        state += np.outer(k, x)
    return dense, np.array(recurrent)


def import_bdh(path):
    raw = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if blob != OFFICIAL_BLOB:
        raise ValueError("BDH source does not match reviewed upstream blob")
    spec = importlib.util.spec_from_file_location("archi_pinned_bdh", path)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run(args):
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise SystemExit("Mac arm64 required; no model runs performed.")
    import torch
    from torch import nn
    bdh = import_bdh(args.bdh.resolve())
    torch.set_num_threads(2)
    # CPU primary for deterministic comparisons; no GPU/energy claims.
    device = torch.device("cpu")
    class Transformer(nn.Module):
        def __init__(self):
            super().__init__()
            self.embed = nn.Embedding(16, 32)
            self.pos = nn.Embedding(32, 32)
            self.layer = nn.TransformerEncoderLayer(32, 4, 128, dropout=0,
                batch_first=True, norm_first=True)
            self.out = nn.Linear(32, 16, bias=False)
        def forward(self, x):
            t = x.size(1)
            y = self.embed(x) + self.pos(torch.arange(t, device=x.device))
            mask = torch.triu(torch.ones(t,t,dtype=torch.bool,device=x.device), diagonal=1)
            return self.out(self.layer(y, src_mask=mask)), None

    def hash_params(model):
        h = hashlib.sha256()
        for key, value in sorted(model.named_parameters()):
            h.update(key.encode() + str(tuple(value.shape)).encode() + str(value.dtype).encode())
            h.update(value.detach().cpu().contiguous().numpy().tobytes())
        return h.hexdigest()

    def prediction(model, ep, lane, disabled=False, capture=False):
        xs, key, answer = ep
        seq = tokens(xs, key, lane)
        x = torch.tensor([seq], device=device)
        sample = {}
        original = None
        if hasattr(model, "attn"):
            original = model.attn.forward
            def instrument(Q, K, V):
                result = original(Q, K, V)
                if capture:
                    t = Q.shape[2]
                    phases = torch.arange(t, dtype=model.attn.freqs.dtype).view(1,1,-1,1) * model.attn.freqs
                    qr = model.attn.rope(phases, Q)
                    # This is the mathematically equivalent prefix state, not
                    # a persistent upstream model parameter or allocated cache.
                    state = qr[:,:,:-1,:].transpose(-2,-1) @ V[:,:,:-1,:]
                    if disabled:
                        state = torch.zeros_like(state)
                    sample.update(synaptic_prefix_norm=float(state.norm()),
                        sparse_fraction=float((Q == 0).float().mean()),
                        attention_output_norm=0.0 if disabled else float(result.norm()))
                return torch.zeros_like(result) if disabled else result
            model.attn.forward = instrument
        try:
            with torch.no_grad():
                start = time.perf_counter_ns()
                logits, _ = model(x)
                pred = int(logits[0,-1].argmax())
                elapsed = time.perf_counter_ns() - start
            if not math.isfinite(float(logits.norm())):
                raise ValueError("nonfinite logits")
        finally:
            if original is not None:
                model.attn.forward = original
        return dict(correct=int(pred == answer), prediction=pred, tokens=len(seq),
                    forward_ns=elapsed, neural=sample)

    def train(model, seed):
        model.train()
        optim = torch.optim.AdamW(model.parameters(), lr=.003)
        rng = random.Random(seed)
        start_hash = hash_params(model)
        before = [p.detach().clone() for p in model.parameters()]
        start = time.perf_counter_ns()
        for step in range(args.steps):
            lane = LANES[step % 3]
            batch = [episode(rng) for _ in range(16)]
            x = torch.tensor([tokens(e,k,lane) for e,k,_ in batch],device=device)
            y = torch.tensor([a for _,_,a in batch],device=device)
            optim.zero_grad()
            logits, _ = model(x)
            loss = nn.functional.cross_entropy(logits[:,-1],y)
            if not torch.isfinite(loss):
                raise ValueError("nonfinite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1)
            optim.step()
        model.eval()
        return dict(initial_hash=start_hash, trained_hash=hash_params(model),
                    train_delta_l2=math.sqrt(sum(float((p-b).square().sum()) for p,b in zip(model.parameters(),before))),
                    parameters=sum(p.numel() for p in model.parameters()),
                    training_ns=time.perf_counter_ns()-start)

    rows, trains = [], []
    with NativePolicy() as policy:
        for seed in range(args.seeds):
            models = {}
            for name in ("transformer","bdh"):
                torch.manual_seed(seed)
                model = Transformer() if name == "transformer" else bdh.BDH(bdh.BDHConfig(
                    n_layer=1,n_embd=32,n_head=4,mlp_internal_dim_multiplier=4,vocab_size=16,dropout=0))
                model.to(device)
                trains.append(dict(seed=seed, architecture=name, **train(model, seed+1000)))
                models[name] = model
            streams = {split: [episode(random.Random(seed*1000000 + offset+i), length)
                        for i in range(args.cases)] for split,offset,length in
                       [("calibration",10000,8),("heldout",20000,8),("transfer",30000,12)]}
            for condition in CONDITIONS:
                model = models["transformer" if condition in ("E01","E02") else "bdh"]
                bound_hash = hash_params(model)
                adaptive = condition in ("E02","E05","E06")
                q, z = [.5]*3, [0.]*3
                for split in ("pre","calibration","heldout","transfer","retention","reset"):
                    episodes = streams[split] if split in streams else streams["heldout"]
                    for i, ep in enumerate(episodes):
                        # Held-out/pre/post checks never update the controller.
                        lane = (LANES[i%3] if split=="calibration" and i<12 else choose(q,z)) if adaptive else "expand"
                        if split == "retention":
                            # A returns after B: original A demonstrations are
                            # removed from current context; E06 has bounded,
                            # context-keyed external access to visible A support.
                            distraction = streams["transfer"][i][0]
                            ep = ((ep[0][-4:] if condition=="E06" else []) + distraction[-4:], ep[1], ep[2])
                            if condition=="E06":
                                # Selective recall using known A identity; exclude B.
                                ep = (episodes[i][0][-4:], ep[1],ep[2])
                        if split == "reset":
                            ep = ([],ep[1],ep[2])
                        receipt = prediction(model,ep,lane,condition=="E04",capture=True)
                        before = list(q)
                        controller_ns = 0
                        delta = [0.]*3
                        coupled = [0.]*3
                        if adaptive and split=="calibration":
                            begin = time.perf_counter_ns()
                            update = policy.update(q,lane,receipt["correct"])
                            controller_ns = time.perf_counter_ns() - begin
                            q = update["candidate"]
                            delta, coupled = update["delta"],update["coupled"]
                            z = [max(-.5,min(.5,a+b)) for a,b in zip(z,coupled)]
                        rows.append(dict(seed=seed,condition=condition,split=split,index=i,lane=lane,
                            q_before=before,q_after=list(q),q_delta=delta,coupled_delta=coupled,
                            external_adjustment=list(z),controller_ns=controller_ns,parameter_sha256=bound_hash,**receipt))
                if condition in ("E01","E03"):
                    for fixed in LANES:
                        for i, ep in enumerate(streams["heldout"]):
                            receipt = prediction(model,ep,fixed,capture=True)
                            rows.append(dict(seed=seed,condition=condition,split="fixed_"+fixed,
                                index=i,lane=fixed,q_before=[.5]*3,q_after=[.5]*3,
                                q_delta=[0.]*3,coupled_delta=[0.]*3,external_adjustment=[0.]*3,
                                controller_ns=0,parameter_sha256=bound_hash,**receipt))
                if hash_params(model) != bound_hash:
                    raise ValueError("frozen inference parameter drift")
    summary = []
    for condition in CONDITIONS:
        for split in ("pre","calibration","heldout","transfer","retention","reset"):
            rr = [r for r in rows if r["condition"]==condition and r["split"]==split]
            summary.append(dict(condition=condition,split=split,n=len(rr),
                accuracy=statistics.mean(r["correct"] for r in rr),
                median_forward_ns=statistics.median(r["forward_ns"] for r in rr),
                mean_tokens=statistics.mean(r["tokens"] for r in rr),
                max_q_step=max(math.sqrt(sum(d*d for d in r["q_delta"])) for r in rr)))
    for condition in ("E01","E03"):
        for lane in LANES:
            rr=[r for r in rows if r["condition"]==condition and r["split"]=="fixed_"+lane]
            summary.append(dict(condition=condition,split="fixed_"+lane,n=len(rr),
                accuracy=statistics.mean(r["correct"] for r in rr),
                median_forward_ns=statistics.median(r["forward_ns"] for r in rr),
                mean_tokens=statistics.mean(r["tokens"] for r in rr)))
    # Fixed-lane data are recorded on the same held-out cases to distinguish
    # useful decision adaptation from a lucky constant retrieval strategy.
    # Accuracy differences between treatments are paired by seed, not rows.
    comparisons = []
    for condition in CONDITIONS:
        per_seed = []
        for seed in range(args.seeds):
            def acc(split):
                return statistics.mean(r["correct"] for r in rows if r["seed"]==seed
                    and r["condition"]==condition and r["split"]==split)
            per_seed.append(dict(seed=seed, improvement=acc("heldout")-acc("pre"),
                retention_gap=acc("retention")-acc("heldout"),
                reset_gap=acc("reset")-acc("heldout"),
                transfer_gap=acc("transfer")-acc("heldout")))
        comparisons.append(dict(condition=condition, per_seed=per_seed))
    contrasts = []
    for left,right in (("E02","E01"),("E05","E03"),("E04","E03"),("E06","E05"),("E03","E01")):
        for split in ("heldout","transfer","retention","reset"):
            pairs=[]
            for seed in range(args.seeds):
                def score(c):
                    return statistics.mean(r["correct"] for r in rows if r["condition"]==c
                        and r["seed"]==seed and r["split"]==split)
                pairs.append(score(left)-score(right))
            contrasts.append(dict(left=left,right=right,split=split,paired_seed_differences=pairs,
                                  mean_difference=statistics.mean(pairs)))
    result = dict(schema="archi-bdh-research/v1", provenance="measured-synthetic-mac-cpu",
        config=dict(seeds=args.seeds,cases=args.cases,steps=args.steps,bdh_blob=OFFICIAL_BLOB,
                    torch=torch.__version__, platform=platform.platform()),
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        training=trains,summary=summary,comparisons=comparisons,contrasts=contrasts,rows=rows)
    # Refuse overwrite; no production or profile destination.
    with args.output.open("x") as f:
        json.dump(result,f,allow_nan=False,indent=2)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bdh",type=Path,required=True,help="existing verified upstream bdh.py")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--seeds",type=int,default=4)
    p.add_argument("--steps",type=int,default=300)
    p.add_argument("--cases",type=int,default=32)
    a=p.parse_args()
    if not (1<=a.seeds<=16 and 1<=a.steps<=2000 and 16<=a.cases<=256):
        p.error("bounded research sizes required")
    if a.output.exists():
        p.error("refusing to overwrite output")
    run(a)

if __name__=="__main__":
    main()
