"""Run offline, synthetic diagnostic cases; never report real-world accuracy."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def load_scenarios(path=None):
    """Return the labeled fixture envelope without modifying its expectations."""
    path = Path(path) if path else ROOT / "fixtures/scenarios.json"
    fixture = json.loads(path.read_text(encoding="utf-8"))
    if fixture.get("synthetic") is not True or not fixture.get("scenarios"):
        raise ValueError("Evaluation requires a nonempty, explicitly synthetic fixture")
    return fixture


def run_evaluation(path=None):
    """Return diagnostic outcomes. All HTTP requests are forbidden in this run."""
    from smishguard_next.service import create_service

    fixture = load_scenarios(path)
    cases = []
    with patch("requests.sessions.Session.request", side_effect=AssertionError("Diagnostic evaluation forbids network access")):
        for scenario in fixture["scenarios"]:
            case = {
                "id": scenario["id"],
                "synthetic": True,
                "mode": scenario["mode"],
                "expected_risks": scenario["expected_risks"],
                "expected_category": scenario.get("expected_category"),
                "notes": scenario["notes"],
            }
            try:
                with tempfile.TemporaryDirectory(prefix="smishguard_scenario_") as temporary:
                    svc = create_service(db_path=Path(temporary) / "messages.sqlite3")
                    for prior in scenario.get("seed_history", []):
                        svc.store.add_message(
                            sender=scenario["sender"], text=prior["text"],
                            received_at=prior["received_at"],
                            claimed_brand=scenario.get("claimed_brand"),
                        )
                    result = svc.analyze(
                        sender=scenario["sender"], text=scenario["text"],
                        received_at="2026-12-01T15:00:00Z",
                        claimed_brand=scenario.get("claimed_brand"),
                        mode=scenario["mode"],
                        relationship=scenario["relationship"],
                        ai_consent=False, scan_consent=False, live_scan=False,
                    )
                    assessment = result["assessment"]
                    failures = []
                    if assessment["risk"] not in scenario["expected_risks"]:
                        failures.append("Risk differs from the intended diagnostic behavior")
                    category = scenario.get("expected_category")
                    if category is not None and assessment["category"] != category:
                        failures.append("Message category differs from the intended behavior")
                    # This is an extraction requirement independent of whether the
                    # policy selects suspicious or insufficient evidence.
                    if scenario["id"] == "obfuscated_delivery_link" and not result.get("urls"):
                        failures.append("Disguised URL was not extracted")
                    if scenario["id"] == "synthetic_cloned_login" and not result.get("page_comparisons"):
                        failures.append("Synthetic copied page was not compared with its reference")
                    baseline = result.get("baseline") or {}
                    case.update(
                        actual_risk=assessment["risk"], actual_category=assessment["category"],
                        baseline_label=baseline.get("label"),
                        reasons=assessment.get("reasons", []),
                        limitations=assessment.get("limitations", []),
                        url_count=len(result.get("urls", [])),
                        comparison_count=len(result.get("page_comparisons", [])),
                        passed=not failures, failures=failures,
                    )
            except Exception as exc:
                case.update(passed=False, failures=[f"{type(exc).__name__}: {exc}"])
            cases.append(case)
    passed = sum(case["passed"] for case in cases)
    return {
        "title": fixture["title"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "synthetic": True,
        "network_allowed": False,
        "method": "Hand-authored development scenarios evaluated on fresh temporary databases; no live provider or AI calls.",
        "interpretation": "A passing case means the implementation meets the stated scenario expectation. This is not an independent test set, a security certification, or real-world detection accuracy.",
        "cases_total": len(cases), "cases_passed": passed,
        "cases_failed": len(cases) - passed,
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "reports/scenario_evaluation.json")
    args = parser.parse_args()
    report = run_evaluation(args.fixtures)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Synthetic diagnostic cases: {report['cases_passed']}/{report['cases_total']} passed")
    for case in report["cases"]:
        if not case["passed"]:
            print(f"FAIL {case['id']}: {'; '.join(case['failures'])}")
    print("These are development checks, not a real-world accuracy benchmark.")
    print(f"Report: {args.out.resolve()}")
    return 1 if report["cases_failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
