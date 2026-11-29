"""Render a cue sheet in one warm session using the desktop Qwen worker."""
import argparse
import hashlib
import json
import subprocess
import sys
import uuid
import wave
from pathlib import Path

worker = Path(__file__).resolve().parents[2] / "desktop/Sources/ARCHiDesktop/Resources/QwenVoice/speech.py"


def record(sheet, destination):
    cues = json.loads(sheet.read_text())
    ids = [cue["id"] for cue in cues]
    if len(ids) != len(set(ids)) or not all(i.isascii() and i.replace("-", "").isalnum() for i in ids):
        raise ValueError("Cue IDs must be unique filename-safe strings")
    destination.mkdir(parents=True, exist_ok=True)
    evidence = []
    with subprocess.Popen([sys.executable, str(worker), "--session", "--audition-dir", str(destination)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
        try:
            for cue in cues:
                key = str(uuid.uuid4())
                request = {name: cue[name] for name in ("voice", "instruction", "text")}
                child.stdin.write(json.dumps(dict(id=key, **request)) + "\n")
                child.stdin.flush()
                if child.stdout.readline().strip() != key:
                    raise RuntimeError(f"Qwen did not finish {cue['id']}")
                take = destination / f"{key}.wav"
                with wave.open(str(take)) as audio:
                    if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, 24000) or not audio.getnframes():
                        raise ValueError("Invalid Qwen WAV")
                    frames = audio.getnframes()
                take = take.replace(destination / f"{cue['id']}.wav")
                evidence.append(dict(cue, frames=frames, sha256=hashlib.sha256(take.read_bytes()).hexdigest()))
        finally:
            child.stdin.close()
    if child.returncode:
        raise RuntimeError(f"Voice worker exited {child.returncode}")
    (destination / "takes.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    record(args.sheet, args.destination)
