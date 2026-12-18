"""Research-only recirculation contract. No provider, model loader, or profile writes.

Implements the causal scheduling and Eq. (1)-(2) arithmetic of arXiv:2608.17981v3.
A verified backend must implement first_pass/replay_upper with same-token cache
replacement (including any recurrent state). A callback that only reads activations
does not satisfy that contract. This module does not qualify any Qwen backend.
"""
from dataclasses import dataclass
import numpy as np

CONDITIONS = ("E01", "E02", "E03", "E04", "E05", "E06")

@dataclass(frozen=True)
class Path:
    source: int
    destination: int
    layers: int
    alpha: float
    beta: float = 1.0
    ramp: int = 0

    def __post_init__(self):
        if not (0 <= self.destination < self.source < self.layers):
            raise ValueError("source must be deeper than destination")
        if not (np.isfinite(self.alpha) and np.isfinite(self.beta)
                and 0 <= self.alpha <= 1 and 0 <= self.beta <= 1):
            raise ValueError("invalid mixing coefficients")
        if type(self.ramp) is not int or self.ramp < 0:
            raise ValueError("invalid ramp")

    def coefficient(self, position):
        if type(position) is not int or position < 0:
            raise ValueError("invalid token position")
        return self.alpha * (min(position / self.ramp, 1) if self.ramp else 1)

def norm_mix(destination, source, alpha, beta=1.0):
    d, s = np.asarray(destination, dtype=np.float64), np.asarray(source, dtype=np.float64)
    if d.ndim != 1 or d.shape != s.shape or not d.size:
        raise ValueError("residuals must have the same nonempty vector shape")
    if not (np.isfinite(d).all() and np.isfinite(s).all()
            and np.isfinite(alpha) and np.isfinite(beta)
            and 0 <= alpha <= 1 and 0 <= beta <= 1):
        raise ValueError("invalid residual or coefficient")
    dn, sn = np.linalg.norm(d), np.linalg.norm(s)
    if not np.isfinite(dn) or not np.isfinite(sn):
        raise ValueError("nonfinite norm")
    # Explicit deterministic zero-source policy (paper leaves division by zero undefined).
    normalized = (s / sn) * dn if sn else np.zeros_like(s)
    mixed = beta * d + alpha * normalized
    if not np.isfinite(mixed).all():
        raise ValueError("nonfinite mixture")
    return mixed

@dataclass(frozen=True)
class FirstPass:
    logits: np.ndarray
    destination: np.ndarray
    source: np.ndarray

def step(backend, token, position, path, mode="recirculation", coefficients=None):
    """Reference SERIAL scheduler, not paper's overlapped performance implementation.

    backend.first_pass(token, position, path) -> FirstPass
    backend.replay_upper(position, path.destination, residual) -> replay logits
    Replay MUST roll back/overwrite upper-layer cache at the same token, and
    preserve lower-layer cache. Recirculation returns first-pass logits, unlike
    loop mode. An exception invalidates the entire backend context.
    """
    if mode not in ("baseline", "loop", "recirculation"):
        raise ValueError("unknown mode")
    if type(position) is not int or position < 0:
        raise ValueError("invalid token position")
    if coefficients is not None and mode != "recirculation":
        raise ValueError("coefficients only valid for recirculation")
    first = backend.first_pass(token, position, path)
    logits = np.array(first.logits, copy=True)
    if not logits.size or not np.isfinite(logits).all():
        raise ValueError("nonfinite first-pass logits")
    if mode == "baseline":
        return logits, None
    if mode == "loop":
        replacement = np.array(first.source, copy=True)
        if replacement.shape != np.asarray(first.destination).shape or not np.isfinite(replacement).all():
            raise ValueError("invalid loop residual")
        alpha, beta = 1., 0.
    else:
        alpha, beta = coefficients if coefficients is not None else (path.coefficient(position), path.beta)
        replacement = norm_mix(first.destination, first.source, alpha, beta)
    d = np.asarray(first.destination)
    delta_norm = float(np.linalg.norm(replacement - d))
    receipt = dict(position=position, source=path.source, destination=path.destination,
                   alpha=float(alpha), beta=float(beta), delta_l2=delta_norm,
                   readout="replay" if mode == "loop" else "first")
    replay = np.array(backend.replay_upper(position, path.destination, replacement), copy=True)
    if replay.shape != logits.shape or not np.isfinite(replay).all():
        raise ValueError("invalid replay logits")
    return (replay if mode == "loop" else logits), receipt

class Q2EFeedback:
    """New research actuator, using existing BDH NativePolicy.update contract.

    Calibrate only on independent verified outcomes; freeze before evaluation.
    No model confidence is admitted as outcome evidence. No full native decision
    wrapper is claimed. Lane mapping is authored, not learned coupling.
    """
    def __init__(self, policy):
        self.policy = policy
        self.q, self.z = [.5]*3, [0.]*3
        self.frozen = False

    def lane(self):
        from .bdh_experiment import choose
        return choose(self.q, self.z)

    def alpha(self):
        return {"retain": .04, "expand": .09, "repair": .15}[self.lane()]

    def observe(self, useful):
        if self.frozen or type(useful) is not bool:
            raise ValueError("only calibration bool outcomes may update policy")
        r = self.policy.update(self.q, self.lane(), useful)
        self.q, self.z = r["candidate"], r["coupled"]
        return r

    def freeze(self):
        self.frozen = True
