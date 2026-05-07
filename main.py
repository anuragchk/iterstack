"""
main.py — Iterstack Platform Entry Point

Runs the full agent loop:
  Analyst → Planner → Human Gate → Executor → Critic

Usage:
    python main.py                       # Full chain with mock connector
    python main.py --connector mock      # Same, explicit
    python main.py --skip-hitl           # Skip human gate (auto-approve top hypothesis)
    python main.py --analyst-only        # Run just the Analyst (Phase 2 mode)
"""

import os
import json
import argparse
from dotenv import load_dotenv

load_dotenv()


def get_connector(connector_name: str):
    """Connector factory — returns the right connector based on config."""
    if connector_name == "mock":
        from iter_platform.connectors.mock import MockConnector
        return MockConnector()

    elif connector_name == "ga4":
        from iter_platform.connectors.ga4 import GA4Connector
        return GA4Connector()

    elif connector_name == "mixpanel":
        from iter_platform.connectors.mixpanel import MixpanelConnector
        return MixpanelConnector()

    elif connector_name == "amplitude":
        from iter_platform.connectors.amplitude import AmplitudeConnector
        return AmplitudeConnector()

    else:
        raise ValueError(
            f"Unknown connector: '{connector_name}'. "
            f"Available: mock, ga4, mixpanel, amplitude."
        )


def run_hitl_gate(planner_output, skip_hitl: bool = False):
    """
    Human-in-the-loop gate — reviews the top hypothesis before execution.

    In production this would post to Slack, send an email, or surface a
    dashboard approval. For Phase 3 we use console-based approval.

    Returns:
        Approved hypothesis if approved, None if rejected.
    """
    if not planner_output.hypotheses:
        print("⚠️  No hypotheses to review")
        return None

    top = planner_output.hypotheses[0]

    print(f"\n{'='*50}")
    print(f"👤 Human Review Gate")
    print(f"{'='*50}")
    print(f"\nTop hypothesis (rank {top.rank}):")
    print(f"  Title: {top.title}")
    print(f"  Confidence: {top.confidence}")
    print(f"  Expected impact: {top.expected_impact}")
    print(f"  Rationale: {top.rationale}")
    print(f"\n  Experiment config:")
    print(f"    Type: {top.experiment_config_hint.type}")
    print(f"    Audience: {top.experiment_config_hint.audience}")
    print(f"    Primary metric: {top.experiment_config_hint.primary_metric}")
    print(f"    Guardrails: {top.experiment_config_hint.guardrail_metrics}")

    if skip_hitl:
        print(f"\n  ⚡ --skip-hitl flag set — auto-approving\n")
        return top

    print(f"\n  Approve and proceed to Executor? [y/N]: ", end="", flush=True)
    response = input().strip().lower()

    if response == "y":
        print(f"  ✅ Approved\n")
        return top
    else:
        print(f"  ❌ Rejected — would route back to Planner in production\n")
        return None


def run_platform(connector_name: str = None, skip_hitl: bool = False, analyst_only: bool = False):
    """Run the Iterstack platform end-to-end."""
    connector_name = (connector_name or os.getenv("CONNECTOR", "mock")).lower()

    print(f"""
╔══════════════════════════════════════════════╗
║          Iterstack Platform v0.3.0           ║
║   Full Agent Loop: Analyst → Planner →       ║
║          Executor → Critic                   ║
╚══════════════════════════════════════════════╝
Connector : {connector_name}
""")

    # ── Step 1: Initialize connector ─────────────────────────────────────────
    try:
        connector = get_connector(connector_name)
    except ValueError as e:
        print(f"❌ {e}")
        return

    # ── Step 2: Run Analyst Agent ─────────────────────────────────────────────
    from core.agents.analyst import AnalystAgent
    analyst = AnalystAgent(connector=connector)
    analyst_signal_dict = analyst.run()

    if analyst_only:
        print("\n📊 Analyst Signal (analyst-only mode):")
        print(json.dumps(analyst_signal_dict, indent=2))
        return analyst_signal_dict

    # Validate the analyst signal against the contract
    from core.contracts.analyst import AnalystSignal
    try:
        analyst_signal = AnalystSignal(**analyst_signal_dict)
    except Exception as e:
        print(f"❌ Analyst output failed schema validation: {e}")
        return

    if not analyst_signal.anomalies:
        print("\n✅ No anomalies detected — nothing to do this cycle.")
        return

    # ── Step 3: Run Planner Agent ─────────────────────────────────────────────
    from core.agents.planner import PlannerAgent
    planner = PlannerAgent()
    planner_output = planner.run(analyst_signal)

    if not planner_output.hypotheses:
        print("\n⚠️  Planner returned no hypotheses. Cycle complete.")
        return

    # ── Step 4: Human-in-the-loop gate ───────────────────────────────────────
    approved_hypothesis = run_hitl_gate(planner_output, skip_hitl=skip_hitl)

    if approved_hypothesis is None:
        print("Cycle ended at HITL gate.")
        return

    # ── Step 5: Run Executor Agent ────────────────────────────────────────────
    from core.agents.executor import ExecutorAgent
    executor = ExecutorAgent()

    # Use the top anomaly's previous rate as baseline
    baseline_rate = analyst_signal.anomalies[0].previous_rate
    executor_output = executor.run(approved_hypothesis, baseline_rate=baseline_rate)

    if executor_output.status != "launched":
        print(f"❌ Executor failed: {executor_output.error_message}")
        return

    print(f"\n📌 Experiment launched: {executor_output.experiment_id}")
    print(f"   Flag: {executor_output.config.flag_name}")
    print(f"   Sample size: {executor_output.config.minimum_sample_size}")
    print(f"   Expected runtime: {executor_output.config.expected_runtime_days} days")

    # ── Step 6: Run Critic Agent (simulating a check after some time) ────────
    print(f"\n--- Simulating time passing... experiments now have data ---")

    from core.agents.critic import CriticAgent
    critic = CriticAgent()
    critic_output = critic.run([executor_output])

    # ── Step 7: Display final results ─────────────────────────────────────────
    print(f"\n{'='*50}")
    print(f"🎯 Cycle Complete")
    print(f"{'='*50}")
    print(f"\nAnomaly: {analyst_signal.top_priority}")
    print(f"Hypotheses generated: {len(planner_output.hypotheses)}")
    print(f"Experiment launched: {executor_output.experiment_id}")
    print(f"\nCritic verdicts:")
    for v in critic_output.verdicts:
        print(f"  • {v.experiment_id}: {v.decision.upper()}")
        print(f"    {v.reasoning}")
        print(f"    Lift: {v.current_lift}, p-value: {v.statistical_significance}")

    print(f"\n→ Phase 5 will add the Synthesizer Agent to write the cycle summary.")
    print(f"→ Phase 4 will persist this run with full agent traces.\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Iterstack Platform")
    parser.add_argument(
        "--connector",
        choices=["mock", "ga4", "mixpanel", "amplitude"],
        help="Data connector to use",
    )
    parser.add_argument(
        "--skip-hitl",
        action="store_true",
        help="Skip human-in-the-loop gate (auto-approve top hypothesis)",
    )
    parser.add_argument(
        "--analyst-only",
        action="store_true",
        help="Run just the Analyst Agent (Phase 2 mode)",
    )
    args = parser.parse_args()
    run_platform(
        connector_name=args.connector,
        skip_hitl=args.skip_hitl,
        analyst_only=args.analyst_only,
    )
