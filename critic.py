"""
core/agents/critic.py

Critic Agent — fourth agent in the Iterstack platform loop.

Responsibilities:
  - Monitor live experiments
  - Calculate statistical significance
  - Check guardrail metrics for degradation
  - Recommend ship_winner / kill_loser / continue / extend_runtime

This is the reflection loop in agentic terminology — the system
evaluating its own output. The Critic is what makes Iterstack
self-improving by catching losers early and shipping winners faster.
"""

import os
import json
import anthropic
from datetime import datetime
from dotenv import load_dotenv

from core.contracts.executor import ExecutorOutput
from core.contracts.critic import CriticOutput
from core.agents.tools.statistical_tests import (
    get_experiment_results,
    calculate_significance,
    check_guardrails,
)

load_dotenv()


TOOLS = [
    {
        "name": "get_experiment_results",
        "description": (
            "Fetches current results for an experiment: visitors per variant, "
            "conversions per variant, days running, and guardrail metric status."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "experiment_id": {"type": "string", "description": "Experiment ID"},
            },
            "required": ["experiment_id"],
        },
    },
    {
        "name": "calculate_significance",
        "description": (
            "Calculates statistical significance (p-value), observed lift, "
            "and confidence interval for an experiment."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "experiment_id": {"type": "string", "description": "Experiment ID"},
            },
            "required": ["experiment_id"],
        },
    },
    {
        "name": "check_guardrails",
        "description": (
            "Checks guardrail metrics — returns status (ok/warning/critical) "
            "for each guardrail. Used to detect collateral damage."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "experiment_id": {"type": "string", "description": "Experiment ID"},
            },
            "required": ["experiment_id"],
        },
    },
]


SYSTEM_PROMPT = """You are the Critic Agent in the Iterstack platform.

Your job: evaluate live experiments and decide what to do with each.

For each experiment:
1. Fetch current results via get_experiment_results
2. Calculate statistical significance via calculate_significance
3. Check guardrail metrics via check_guardrails
4. Decide: continue / ship_winner / kill_loser / extend_runtime

Decision rules:
- ship_winner: significant positive lift (p < 0.05) AND all guardrails OK
- kill_loser: significant negative lift OR any critical guardrail breach
- extend_runtime: trending positive but not yet significant, days_running < expected
- continue: too early, keep monitoring

Be decisive but honest. If guardrails are degrading, recommend kill_loser
even with positive lift on the primary metric.

Output ONLY a valid JSON object — no prose, no markdown.

Output schema:
{
  "verdicts": [
    {
      "experiment_id": "...",
      "decision": "ship_winner | kill_loser | continue | extend_runtime",
      "confidence": "high | medium | low",
      "statistical_significance": <p-value 0-1>,
      "current_lift": <observed lift>,
      "days_running": <integer>,
      "reasoning": "Plain English explanation",
      "recommended_action": "Concrete next step"
    }
  ],
  "evaluated_at": "<ISO timestamp>",
  "experiments_killed": <count>,
  "experiments_shipped": <count>
}"""


class CriticAgent:
    """Critic Agent — evaluates live experiments and produces verdicts."""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    def run(self, live_experiments: list[ExecutorOutput]) -> CriticOutput:
        """
        Evaluate all running experiments and produce verdicts.

        Args:
            live_experiments: list of currently running experiments

        Returns:
            CriticOutput with verdicts for each experiment
        """
        if not live_experiments:
            print("⚠️  No live experiments to evaluate")
            return CriticOutput(
                verdicts=[],
                evaluated_at=datetime.utcnow(),
                experiments_killed=0,
                experiments_shipped=0,
            )

        print(f"\n{'='*50}")
        print(f"📊 Critic Agent starting")
        print(f"   Evaluating {len(live_experiments)} live experiment(s)")
        print(f"{'='*50}\n")

        exp_summary = "\n".join(
            f"- {e.experiment_id} ({e.config.flag_name}, primary metric: {e.config.primary_metric})"
            for e in live_experiments
        )
        user_message = (
            f"Evaluate these live experiments and produce verdicts:\n\n"
            f"{exp_summary}\n\n"
            f"For each one: get results, calculate significance, check guardrails, decide."
        )

        messages = [{"role": "user", "content": user_message}]
        max_iterations = 8
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2500,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            if response.stop_reason == "tool_use":
                tool_calls = [b for b in response.content if b.type == "tool_use"]
                tool_results = []

                for tool_call in tool_calls:
                    print(f"  → Tool: {tool_call.name}({tool_call.input.get('experiment_id', '')})")

                    if tool_call.name == "get_experiment_results":
                        result = get_experiment_results(**tool_call.input)
                    elif tool_call.name == "calculate_significance":
                        result = calculate_significance(**tool_call.input)
                    elif tool_call.name == "check_guardrails":
                        result = check_guardrails(**tool_call.input)
                    else:
                        result = {"error": f"Unknown tool: {tool_call.name}"}

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": json.dumps(result),
                    })

                messages.append({"role": "assistant", "content": response.content})
                messages.append({"role": "user", "content": tool_results})

            elif response.stop_reason == "end_turn":
                final_text = next((b.text for b in response.content if hasattr(b, "text")), "")
                print("✅ Critic Agent complete\n")
                return self._parse_output(final_text)

            else:
                break

        print("⚠️  Critic Agent hit max iterations")
        return CriticOutput(
            verdicts=[],
            evaluated_at=datetime.utcnow(),
            experiments_killed=0,
            experiments_shipped=0,
        )

    def _parse_output(self, text: str) -> CriticOutput:
        try:
            clean = text.strip()
            if clean.startswith("```"):
                lines = clean.split("\n")
                clean = "\n".join(lines[1:-1])
            start = clean.find("{")
            end = clean.rfind("}") + 1
            data = json.loads(clean[start:end])

            # Coerce evaluated_at to datetime
            if "evaluated_at" in data and isinstance(data["evaluated_at"], str):
                try:
                    data["evaluated_at"] = datetime.fromisoformat(
                        data["evaluated_at"].replace("Z", "+00:00")
                    )
                except ValueError:
                    data["evaluated_at"] = datetime.utcnow()
            else:
                data["evaluated_at"] = datetime.utcnow()

            return CriticOutput(**data)

        except Exception as e:
            print(f"⚠️  Could not parse Critic output: {e}")
            return CriticOutput(
                verdicts=[],
                evaluated_at=datetime.utcnow(),
                experiments_killed=0,
                experiments_shipped=0,
            )
