"""Summarize explicit synthetic qualification trials and retain every failed attempt."""
import json
from pathlib import Path
from statistics import median
import sys


def summarize(directory):
    summary = {}
    cases = None
    for tag in ("qwen3-q8", "qwen3-ffn-q4"):
        report = json.loads((directory / f"{tag}.json").read_text())
        rows = report["trials"]
        keys = [(r["case"], r["buried"], r["expectedVerdict"], tuple(r["expectedCitations"])) for r in rows]
        if (report["model"] != f"archi-lab:{tag}" or report["plannedTrials"] != len(rows)
                or len(set(keys)) != len(rows) or len(rows) != 9 or (cases is not None and keys != cases)):
            raise ValueError(f"Incomplete or mismatched trials for {tag}")
        cases = keys
        stats = {"digest": report["digest"], "attempts": len(rows),
                 "correctVerdictAndCitations": sum(r["status"] == "PASS" for r in rows),
                 "errors": sum(r["status"] == "ERROR" for r in rows),
                 "falsePasses": sum(r.get("verdict") == "PASS" and r["expectedVerdict"] != "PASS" for r in rows),
                 "buriedCorrect": sum(r["buried"] and r["status"] == "PASS" for r in rows)}
        for field in ("firstContentMs", "decodeTokensPerSecond"):
            values = [r[field] for r in rows if field in r]
            stats[field] = {"reported": len(values), "median": median(values) if values else None}
        summary[tag] = stats
    if len({arm["digest"] for arm in summary.values()}) != 2:
        raise ValueError("Both model aliases resolved to the same digest")
    return summary


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
