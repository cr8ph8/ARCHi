"""Research-only schedule and receipt checks for ARCHi residual recurrence.

No model loader, provider calls, profile writes, or backend implementation.
The backend owner must implement actual layer execution and evidence collection.
"""
from dataclasses import dataclass
import math
import re
from .bdh_experiment import LANES, choose

CONDITIONS = ("C0", "C1", "C2", "C3", "C4", "C5")

@dataclass(frozen=True)
class Plan:
    condition: str
    depths: int
    start: int
    width: int
    layers: tuple[int, ...]
    lane: str | None
    repeated: bool

def plan(condition, depth, windows, *, q=None, z=None, score=None, threshold=None):
    """Equal-size early/middle/late windows, frozen before held-out evaluation.

    score is a boundary-specific calibrated estimate of current competence,
    not a final answer's gold score. Adaptive schedules are completed only
    after observing the first traversal. Q2E selects window, not model weights.
    """
    if condition not in CONDITIONS or type(depth) is not int or depth < 3:
        raise ValueError("invalid arm/depth")
    if len(windows) != 3 or any(len(w) != 2 for w in windows):
        raise ValueError("three qualified windows required")
    if any(type(v) is not int for w in windows for v in w):
        raise ValueError("integer windows required")
    widths = {b-a for a,b in windows}
    if len(widths)!=1 or any(not 0<=a<b<=depth for a,b in windows):
        raise ValueError("same-width in-range windows required")
    if len(set(tuple(w) for w in windows))!=3:
        raise ValueError("distinct windows required")
    lane = None
    index = 1
    if condition in ("C3","C5"):
        if q is None or z is None or len(q)!=3 or len(z)!=3 or any(
            not math.isfinite(x) for x in (*q,*z)) or any(not 0<=x<=1 for x in q):
            raise ValueError("valid attributed Q2E state required")
        lane = choose(q,z)
        index = LANES.index(lane)
    a,b=windows[index]
    repeat = condition != "C0"
    if condition in ("C4","C5"):
        if score is None or threshold is None or not all(
            math.isfinite(x) and 0<=x<=1 for x in (score,threshold)):
            raise ValueError("qualified boundary score required")
        repeat=score < threshold
    block=tuple(range(a,b))
    if repeat and condition=="C1":
        block=tuple(j for i in block for j in (i,i))
    elif repeat:
        block=block+block
    return Plan(condition, depth, a,b-a, tuple(range(a))+block+tuple(range(b,depth)),lane,repeat)

def update_policy(native, q, z, lane, useful, *, coupling="full"):
    """Use existing BDH native parity bridge; only verified calibration outcomes.
    For tests, a reference oracle can be injected; never label it native.
    """
    if type(useful) is not bool or lane not in LANES or coupling not in ("full","diagonal","zero"):
        raise ValueError("invalid attributed calibration update")
    result=native.update(q,lane,useful)
    delta=result["delta"]
    mapped=result["coupled"] if coupling=="full" else [
        (.5 if coupling=="diagonal" else 0)*x for x in delta]
    return result["candidate"], [max(-.5,min(.5,a+b)) for a,b in zip(z,mapped)]

def validate_observation(expected, receipt):
    """Fail closed on unsupported execution. A receipt is an owner assertion,
    not independent authentication. No-cache qualification only; each forward
    must record its actual layer traversal (not an echoed requested schedule).
    """
    if receipt.get("cache_mode")!="disabled":
        raise ValueError("cache-bearing recurrence not qualified")
    if receipt.get("actual_layers")!=list(expected.layers):
        raise ValueError("observed traversal mismatch")
    a,b=receipt.get("parameter_sha256_before"),receipt.get("parameter_sha256_after")
    if not isinstance(a,str) or not re.fullmatch(r"[0-9a-f]{64}",a) or a!=b:
        raise ValueError("frozen parameter integrity not established")
    norms=receipt.get("residual_l2")
    if not isinstance(norms,list) or len(norms)!=len(expected.layers) or any(
        not isinstance(n,(int,float)) or isinstance(n,bool) or not math.isfinite(n) or n<0 for n in norms):
        raise ValueError("missing or invalid observed residual norms")
    return True

def summarize(rows):
    """Use all attempted tasks; compute per success includes failed attempts.
    Missing measurements remain unavailable, never zero-filled.
    """
    if not rows:
        raise ValueError("no observed trials")
    if any(type(r.get("correct")) is not bool for r in rows):
        raise ValueError("independent outcome required")
    success=sum(r["correct"] for r in rows)
    def measured_total(key):
        vals=[r.get(key) for r in rows]
        if any(v is None for v in vals): return None
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in vals):
            raise ValueError("invalid metric")
        return sum(vals)
    out={"n":len(rows),"successes":success,"accuracy":success/len(rows)}
    for key in ("wall_seconds","layer_token_executions","generated_tokens","energy_joules"):
        total=measured_total(key)
        out[key]=total
        out[key+"_per_success"]=total/success if success and total is not None else None
    probs=[r.get("probability") for r in rows]
    if any(p is not None and (isinstance(p,bool) or not isinstance(p,(int,float)) or not math.isfinite(p) or not 0<=p<=1) for p in probs):
        raise ValueError("invalid probability")
    out["calibration_n"]=sum(p is not None for p in probs)
    out["brier"]=sum((p-r["correct"])**2 for p,r in zip(probs,rows) if p is not None)/out["calibration_n"] if out["calibration_n"] else None
    return out
