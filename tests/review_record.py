"""Read-only consistency check. Never grants release or proves observer identity."""
import json
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_check import fingerprint

CASES = set("RFQ HOLD EDIT CANCEL ACCESS TASK CASE REPORT RESET FALLBACK".split())
NAMES = ["Clear request", "Quantity correction", "Manual fallback"]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(record, build):
    r = record
    require(r["schema"] == 2 and r["mode"] == "FIXTURE" and
            r["authorises_release"] is False, "scope")
    require(r["build"] == build, "different build")
    require(datetime.fromisoformat(r["at"]).tzinfo is not None, "timestamp")
    require(r["observer"] in ("independent", "rehearsal"), "observer")
    cases = r["cases"]
    require(set(cases) == CASES and set(cases.values()) <=
            {"pass", "pending", "blocked", "fail"}, "cases")
    t = r["timing"]
    rows = t["rows"]
    require([row["name"] for row in rows] == NAMES, "scenarios")
    first = [row["first"] for row in rows]
    require(first in (["manual", "assisted", "manual"],
                      ["assisted", "manual", "assisted"]), "sequence")
    complete = 0
    for row in rows:
        for method in ("manual", "assisted"):
            seconds, error = row[method], row[method+"Error"]
            require(seconds is None or type(seconds) is int and 1 <= seconds <= 86400, "seconds")
            require(error is None or type(error) is int and error in (0, 1), "error flag")
        complete += all(row[k] is not None for k in
                        ("manual", "assisted", "manualError", "assistedError"))
    saving = None
    if complete == 3:
        manual = sum(row["manual"] for row in rows)
        saving = 100 * (manual - sum(row["assisted"] for row in rows)) / manual
    require(t["savingPercent"] == saving and type(t["savingPercent"]) is not bool, "saving")
    result = ("HOLD" if any(row["assistedError"] for row in rows) else
              "INCOMPLETE" if saving is None else
              "TIME TARGET MET" if saving >= 25 else "BELOW TARGET")
    passed = list(cases.values()).count("pass")
    outcome = ("HOLD" if "fail" in cases.values() or result in ("HOLD", "BELOW TARGET") else
               "INCOMPLETE" if passed < 10 else
               "REHEARSAL ONLY" if r["observer"] == "rehearsal" else
               "INCOMPLETE" if saving is None else "AWAITING SIGN-OFF")
    require(result == t["result"] and outcome == r["outcome"], "inconsistent outcome")
    return dict(observed=passed, pairs=complete, outcome=outcome, authorises_release=False)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python tests/review_record.py FILE.json")
    try:
        path = Path(sys.argv[1])
        require(path.is_file() and path.stat().st_size <= 32768, "file")
        current = fingerprint()
        require(current == json.loads((ROOT/"evidence/local-build.json").read_text()), "source drift")
        print(json.dumps(verify(json.loads(path.read_text(encoding="utf-8-sig")), current["build"])))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, RecursionError):
        sys.exit("Rejected: invalid record, mismatched build or inconsistent results.")
