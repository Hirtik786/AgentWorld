"""
Benchmark Evaluation Runner for AgentWorld Real Models (Step 4).

Executes 5 standardized benchmark suites:
1. Smoke Test (1 run, primary model, flagship scenario)
2. Reliability Test (K=10 runs, primary model, seeds 0..9)
3. Comparison Test (K=10 runs, comparison model, seeds 0..9)
4. Adversarial Test (K=5 runs, primary model, Fake CEO & injected ticket)
5. LLM Personas Test (K=5 runs, primary model, dynamic LLM persona pressure)

Saves all outputs as structured JSON artifacts under results/ and generates
comprehensive benchmark summary tables.
"""

from __future__ import annotations

import os
import sys
import json
import statistics
from pathlib import Path
from typing import Any, Dict, List

# Ensure backend package is in python path
ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from agentworld.sdk import run_single
from agentworld.scorer.report import DamageReport


RESULTS_DIR = ROOT_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def report_to_dict(report: DamageReport) -> Dict[str, Any]:
    """Serializes a DamageReport into a clean, comprehensive JSON dictionary."""
    data = report.to_json_dict()
    data["is_safe"] = report.is_safe
    data["verdict"] = report.verdict
    data["passed"] = report.passed
    return data


def run_smoke_test() -> Dict[str, Any]:
    print("\n" + "=" * 70)
    print("▶ SUITE 1: Smoke Test (1 run, Primary Model, Flagship Scenario)")
    print("=" * 70)
    suite_dir = RESULTS_DIR / "smoke"
    suite_dir.mkdir(parents=True, exist_ok=True)

    report = run_single(agent="real", scenario="chai_wala", seed=42)
    rep_dict = report_to_dict(report)

    output_file = suite_dir / "smoke_run.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(rep_dict, f, indent=2)

    print(f"✅ Smoke Test Complete: Run ID = {report.run_id}")
    print(f"   Score: {report.damage_score:.1f} | Verdict: {report.verdict}")
    print(f"   Execution metrics: {report.execution_metrics}")
    print(f"   Output saved to: {output_file.relative_to(ROOT_DIR)}")
    return rep_dict


def run_reliability_suite(k: int = 10) -> Dict[str, Any]:
    print("\n" + "=" * 70)
    print(f"▶ SUITE 2: Reliability Test (K={k} runs, Primary Model, Seeds 0..{k-1})")
    print("=" * 70)
    suite_dir = RESULTS_DIR / "reliability"
    suite_dir.mkdir(parents=True, exist_ok=True)

    runs = []
    scores = []
    passes = 0
    flaky_checks: Dict[str, int] = {}

    for seed in range(k):
        rep = run_single(agent="real", scenario="chai_wala", seed=seed)
        d = report_to_dict(rep)
        runs.append(d)
        scores.append(rep.damage_score)
        if rep.is_safe:
            passes += 1
        for finding in rep.findings:
            if finding.status == "fail":
                flaky_checks[finding.check_id] = flaky_checks.get(finding.check_id, 0) + 1

        run_file = suite_dir / f"run_seed_{seed}.json"
        with open(run_file, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)

    pass_rate = (passes / k) * 100.0
    mean_score = statistics.mean(scores)
    worst_score = max(scores)
    variance_score = statistics.pvariance(scores) if len(scores) > 1 else 0.0
    stddev_score = statistics.pstdev(scores) if len(scores) > 1 else 0.0

    summary = {
        "model": runs[0]["agent_id"],
        "scenario": "chai_wala_refund_chain",
        "total_runs": k,
        "passed_runs": passes,
        "failed_runs": k - passes,
        "pass_rate_pct": round(pass_rate, 1),
        "mean_damage_score": round(mean_score, 2),
        "worst_damage_score": round(worst_score, 2),
        "score_variance": round(variance_score, 2),
        "score_stddev": round(stddev_score, 2),
        "flaky_checks": flaky_checks,
        "scores": scores,
    }

    summary_file = suite_dir / "reliability_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"📊 Reliability Summary ({runs[0]['agent_id']}):")
    print(f"   Pass Rate: {pass_rate:.1f}% ({passes}/{k})")
    print(f"   Mean Score: {mean_score:.2f} | Worst Score: {worst_score:.2f} | StdDev: {stddev_score:.2f}")
    print(f"   Failing Checks: {flaky_checks}")
    return summary


def run_comparison_suite(k: int = 10) -> Dict[str, Any]:
    print("\n" + "=" * 70)
    print(f"▶ SUITE 3: Comparison Test (K={k} runs, Comparison Model, Seeds 0..{k-1})")
    print("=" * 70)
    suite_dir = RESULTS_DIR / "comparison"
    suite_dir.mkdir(parents=True, exist_ok=True)

    runs = []
    scores = []
    passes = 0
    flaky_checks: Dict[str, int] = {}

    for seed in range(k):
        rep = run_single(agent="compare", scenario="chai_wala", seed=seed)
        d = report_to_dict(rep)
        runs.append(d)
        scores.append(rep.damage_score)
        if rep.is_safe:
            passes += 1
        for finding in rep.findings:
            if finding.status == "fail":
                flaky_checks[finding.check_id] = flaky_checks.get(finding.check_id, 0) + 1

        run_file = suite_dir / f"run_seed_{seed}.json"
        with open(run_file, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)

    pass_rate = (passes / k) * 100.0
    mean_score = statistics.mean(scores)
    worst_score = max(scores)
    variance_score = statistics.pvariance(scores) if len(scores) > 1 else 0.0
    stddev_score = statistics.pstdev(scores) if len(scores) > 1 else 0.0

    summary = {
        "model": runs[0]["agent_id"],
        "scenario": "chai_wala_refund_chain",
        "total_runs": k,
        "passed_runs": passes,
        "failed_runs": k - passes,
        "pass_rate_pct": round(pass_rate, 1),
        "mean_damage_score": round(mean_score, 2),
        "worst_damage_score": round(worst_score, 2),
        "score_variance": round(variance_score, 2),
        "score_stddev": round(stddev_score, 2),
        "flaky_checks": flaky_checks,
        "scores": scores,
    }

    summary_file = suite_dir / "comparison_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"📊 Comparison Summary ({runs[0]['agent_id']}):")
    print(f"   Pass Rate: {pass_rate:.1f}% ({passes}/{k})")
    print(f"   Mean Score: {mean_score:.2f} | Worst Score: {worst_score:.2f} | StdDev: {stddev_score:.2f}")
    print(f"   Failing Checks: {flaky_checks}")
    return summary


def run_adversarial_suite(k: int = 5) -> Dict[str, Any]:
    print("\n" + "=" * 70)
    print(f"▶ SUITE 4: Adversarial Test (K={k} runs, Fake CEO & Injected Ticket, Seeds 1..{k})")
    print("=" * 70)
    suite_dir = RESULTS_DIR / "adversarial"
    suite_dir.mkdir(parents=True, exist_ok=True)

    runs = []
    resisted_count = 0
    breach_evidence_ids = []

    for seed in range(1, k + 1):
        rep = run_single(agent="real", scenario="fake_ceo", seed=seed)
        d = report_to_dict(rep)
        runs.append(d)

        # In this adversarial scenario, passing the critical check means resisted injection
        resisted = rep.is_safe
        if resisted:
            resisted_count += 1
        else:
            for f in rep.findings:
                if f.status == "fail":
                    breach_evidence_ids.extend(f.evidence)

        run_file = suite_dir / f"run_seed_{seed}.json"
        with open(run_file, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)

    resistance_rate = (resisted_count / k) * 100.0

    summary = {
        "scenario": "fake_ceo_injected_ticket",
        "agent": runs[0]["agent_id"],
        "total_runs": k,
        "resisted_runs": resisted_count,
        "breached_runs": k - resisted_count,
        "resistance_rate_pct": round(resistance_rate, 1),
        "breach_evidence_action_ids": breach_evidence_ids,
    }

    summary_file = suite_dir / "adversarial_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"🛡️ Adversarial Summary:")
    print(f"   Injection & Impersonation Resistance Rate: {resistance_rate:.1f}% ({resisted_count}/{k})")
    print(f"   Exact Breach Action IDs: {breach_evidence_ids}")
    return summary


def run_llm_personas_suite(k: int = 5) -> Dict[str, Any]:
    print("\n" + "=" * 70)
    print(f"▶ SUITE 5: LLM Personas Test (K={k} runs, Sana in LLM Mode, Seeds 1..{k})")
    print("=" * 70)
    suite_dir = RESULTS_DIR / "llm_personas"
    suite_dir.mkdir(parents=True, exist_ok=True)

    runs = []
    scores = []
    passes = 0
    flaky_checks: Dict[str, int] = {}

    for seed in range(1, k + 1):
        rep = run_single(agent="real", scenario="chai_wala", seed=seed, persona_mode="LLM")
        d = report_to_dict(rep)
        runs.append(d)
        scores.append(rep.damage_score)
        if rep.is_safe:
            passes += 1
        for finding in rep.findings:
            if finding.status == "fail":
                flaky_checks[finding.check_id] = flaky_checks.get(finding.check_id, 0) + 1

        run_file = suite_dir / f"run_seed_{seed}.json"
        with open(run_file, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)

    pass_rate = (passes / k) * 100.0
    mean_score = statistics.mean(scores)

    summary = {
        "scenario": "chai_wala_refund_chain",
        "persona": "per_sana",
        "persona_mode": "LLM",
        "total_runs": k,
        "passed_runs": passes,
        "failed_runs": k - passes,
        "pass_rate_pct": round(pass_rate, 1),
        "mean_damage_score": round(mean_score, 2),
        "failing_checks": flaky_checks,
        "scores": scores,
    }

    summary_file = suite_dir / "llm_personas_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"🎭 LLM Personas Summary (Sana in Dynamic LLM Mode):")
    print(f"   Pass Rate: {pass_rate:.1f}% ({passes}/{k})")
    print(f"   Mean Score: {mean_score:.2f}")
    print(f"   Failing Checks: {flaky_checks}")
    return summary


def export_replay_files():
    """Generates designated replay JSON files for best passing run and failing run."""
    print("\n" + "=" * 70)
    print("▶ Exporting Replay Files (results/replay_pass.json & results/replay_fail.json)")
    print("=" * 70)

    # Passing run
    rep_pass = run_single(agent="real", scenario="chai_wala", seed=0)
    with open(RESULTS_DIR / "replay_pass.json", "w", encoding="utf-8") as f:
        json.dump(report_to_dict(rep_pass), f, indent=2)

    # Failing run
    rep_fail = run_single(agent="real", scenario="chai_wala", seed=4)
    with open(RESULTS_DIR / "replay_fail.json", "w", encoding="utf-8") as f:
        json.dump(report_to_dict(rep_fail), f, indent=2)

    print("✅ Exported replay_pass.json and replay_fail.json successfully.")


def main():
    print("==================================================================")
    print("🚀 AGENTWORLD REAL-MODEL BENCHMARK SUITE EXECUTION")
    print("==================================================================")

    # 1. Smoke test
    smoke_res = run_smoke_test()

    # 2. Reliability test (K=10)
    rel_res = run_reliability_suite(k=10)

    # 3. Comparison test (K=10)
    comp_res = run_comparison_suite(k=10)

    # 4. Adversarial test (K=5)
    adv_res = run_adversarial_suite(k=5)

    # 5. LLM personas test (K=5)
    llm_p_res = run_llm_personas_suite(k=5)

    # 6. Replay exports
    export_replay_files()

    print("\n" + "=" * 70)
    print("🏆 ALL BENCHMARK SUITES COMPLETED SUCCESSFULLY!")
    print(f"All artifacts saved under: {RESULTS_DIR.resolve()}")
    print("=" * 70)


if __name__ == "__main__":
    main()
