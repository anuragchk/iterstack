"""
main.py — Iterstack Entry Point

Wires the platform together and runs the agent loop.

Phase 2: Analyst Agent only.
Phase 3+: Will add Planner, Executor, Critic, Synthesizer.

Usage:
    python main.py
    python main.py --connector mock
    python main.py --connector ga4   (Phase 3)
"""

import os
import json
import argparse
from dotenv import load_dotenv

load_dotenv()


def get_connector(connector_name: str):
    """
    Connector factory — returns the right connector based on config.

    This is the only place in the platform that knows about
    specific connector implementations. Everything else depends
    on BaseConnector.

    Interview talking point:
      "The factory pattern here means adding a new connector
       is two steps: implement BaseConnector, register it here.
       No other code changes."
    """
    if connector_name == "mock":
        from platform.connectors.mock import MockConnector
        return MockConnector()

    elif connector_name == "ga4":
        from platform.connectors.ga4 import GA4Connector
        return GA4Connector()

    elif connector_name == "mixpanel":
        from platform.connectors.mixpanel import MixpanelConnector
        return MixpanelConnector()

    elif connector_name == "amplitude":
        from platform.connectors.amplitude import AmplitudeConnector
        return AmplitudeConnector()

    else:
        raise ValueError(
            f"Unknown connector: '{connector_name}'. "
            f"Available: mock, ga4, mixpanel, amplitude. "
            f"Check your .env CONNECTOR setting or --connector flag."
        )


def run_platform(connector_name: str = None):
    """
    Run the Iterstack platform for one full cycle.

    Phase 2: Analyst Agent only.
    Returns the analyst signal — ready to pass to Planner in Phase 3.
    """
    # resolve connector — CLI flag > env var > default
    connector_name = (
        connector_name
        or os.getenv("CONNECTOR", "mock")
    ).lower()

    print(f"""
╔══════════════════════════════════════════════╗
║         Iterstack v0.2.0          ║
║         Phase 2 — Analyst Agent              ║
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
    agent = AnalystAgent(connector=connector)
    signal = agent.run()

    # ── Step 3: Display signal ────────────────────────────────────────────────
    print("\n" + "="*50)
    print("📊 Analyst Signal — ready for Planner Agent")
    print("="*50)
    print(json.dumps(signal, indent=2))

    # ── Step 4: Show what comes next ──────────────────────────────────────────
    if "anomalies" in signal and signal["anomalies"]:
        top = signal["anomalies"][0]
        print(f"""
┌─────────────────────────────────────────────┐
│  Top Priority                               │
│  Step    : {top['step']:<34}│
│  Segment : {top['segment']:<34}│
│  Drop    : {str(top['drop_pct']) + '%':<34}│
│  Severity: {top['severity']:<34}│
└─────────────────────────────────────────────┘

→ Phase 3: Planner Agent will generate hypotheses for this signal
→ Phase 4: Run Manager will log this as run_001
""")

    return signal


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Iterstack")
    parser.add_argument(
        "--connector",
        choices=["mock", "ga4", "mixpanel", "amplitude"],
        help="Data connector to use (overrides .env CONNECTOR setting)"
    )
    args = parser.parse_args()
    run_platform(connector_name=args.connector)
