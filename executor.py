"""
core/agents/executor.py

Executor Agent — third agent in the Iterstack platform loop.

Responsibilities:
  - Take an approved hypothesis (from the HITL gate)
  - Calculate required sample size for statistical power
  - Create a feature flag in the configured provider
  - Configure audience targeting and metrics
  - Output ExecutorOutput record for tracking

The Executor only runs AFTER human approval. It's the only agent that
writes to production systems (or in our case, a mock flag provider).
"""

import os
import json
import uuid
import math
import anthropic
from datetime import datetime
from dotenv import load_dotenv

from core.contracts.planner import HypothesisRecord
from core.contracts.executor import ExecutorOutput, ExperimentConfig
from core.agents.tools.flag_provider import create_feature_flag

load_dotenv()


TOOLS = [
    {
        "name": "create_feature_flag",
        "description": (
            "Creates a feature flag in the configured provider. "
            "Returns flag_name and a unique experiment_id. "
            "Call this once you've validated the hypothesis details."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "flag_name": {"type": "string", "description": "Snake_case name for the flag"},
                "audience": {"type": "string", "description": "Audience targeting (mobile, desktop, all_users)"},
                "primary_metric": {"type": "string", "description": "Primary success metric"},
                "variants": {
                    "type": "array",
                    "description": "Variant definitions with allocation percentages",
                    "items": {"type": "object"}
                }
            },
            "required": ["flag_name", "audience", "primary_metric", "variants"],
        },
    },
    {
        "name": "calculate_sample_size",
        "description": (
            "Calculates required sample size for an experiment using power analysis. "
            "Standard 80% power, 5% significance level."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "baseline_rate": {"type": "number", "description": "Baseline conversion rate (0-1)"},
                "minimum_detectable_effect": {
                    "type": "number",
                    "description": "Minimum lift to detect (e.g. 0.03 for 3%)"
                }
            },
            "required": ["baseline_rate", "minimum_detectable_effect"],
        },
    },
]


SYSTEM_PROMPT = """You are the Executor Agent in the Iterstack platform.

Your job: take an approved hypothesis and turn it into a live experiment.

You touch production systems. Be deliberate:
1. Calculate required sample size via calculate_sample_size
2. Create the feature flag via create_feature_flag with proper variants
3. Output a complete experiment configuration

Use a 3% minimum detectable effect by default (good balance of sensitivity/runtime).

Output ONLY a valid JSON object — no prose, no markdown.

Output schema:
{
  "experiment_id": "<from create_feature_flag>",
  "flag_name": "<from create_feature_flag>",
  "config": {
    "flag_name": "...",
    "flag_provider": "internal",
    "variants": [...],
    "audience": {...},
    "primary_metric": "...",
    "guardrail_metrics": [...],
    "minimum_sample_size": <integer>,
    "expected_runtime_days": <integer>
  },
  "hypothesis_id": "<rank-N>",
  "status": "launched",
  "launched_at": "<ISO timestamp>"
}"""


def calculate_sample_size_python(baseline_rate: float, mde: float) -> int:
    """
    Calculate required sample size per variant.

    Standard two-proportion z-test:
      n = (z_alpha + z_beta)^2 * 2 * p * (1-p) / mde^2

    Using 80% power (z_beta=0.84) and 5% significance (z_alpha=1.96).
    Returns sample size per variant (multiply by # of variants for total).
    """
    z_alpha = 1.96
    z_beta = 0.84
    p = baseline_rate
    n = ((z_alpha + z_beta) ** 2) * 2 * p * (1 - p) / (mde ** 2)
    return int(math.ceil(n))


class ExecutorAgent:
    """Executor Agent — configures live experiments from approved hypotheses."""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    def run(self, hypothesis: HypothesisRecord, baseline_rate: float = 0.50) -> ExecutorOutput:
        """
        Configure and launch an experiment from an approved hypothesis.

        Args:
            hypothesis: hypothesis approved by the HITL gate
            baseline_rate: current conversion rate for sample size calculation

        Returns:
            ExecutorOutput with experiment_id and launch status
        """
        print(f"\n{'='*50}")
        print(f"⚡ Executor Agent starting")
        print(f"   Hypothesis: {hypothesis.title}")
        print(f"   Type: {hypothesis.experiment_config_hint.type}")
        print(f"{'='*50}\n")

        user_message = (
            f"Configure an experiment for this approved hypothesis:\n\n"
            f"Title: {hypothesis.title}\n"
            f"Type: {hypothesis.experiment_config_hint.type}\n"
            f"Audience: {hypothesis.experiment_config_hint.audience}\n"
            f"Primary metric: {hypothesis.experiment_config_hint.primary_metric}\n"
            f"Guardrail metrics: {hypothesis.experiment_config_hint.guardrail_metrics}\n"
            f"Baseline conversion rate: {baseline_rate}\n\n"
            f"Calculate sample size with 3% MDE, then create the feature flag."
        )

        messages = [{"role": "user", "content": user_message}]
        max_iterations = 4
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            if response.stop_reason == "tool_use":
                tool_calls = [b for b in response.content if b.type == "tool_use"]
                tool_results = []

                for tool_call in tool_calls:
                    print(f"  → Tool: {tool_call.name}")

                    if tool_call.name == "calculate_sample_size":
                        n = calculate_sample_size_python(**tool_call.input)
                        result = {"sample_size_per_variant": n, "total_sample_size": n * 2}
                        print(f"    Sample size: {n} per variant, {n*2} total\n")
                    elif tool_call.name == "create_feature_flag":
                        result = create_feature_flag(**tool_call.input)
                        print(f"    Flag created: {result['flag_name']}, exp_id: {result['experiment_id']}\n")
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
                print("✅ Executor Agent complete\n")
                return self._parse_output(final_text, hypothesis)

            else:
                break

        print("⚠️  Executor Agent hit max iterations")
        return ExecutorOutput(
            experiment_id="failed",
            config=ExperimentConfig(
                flag_name="failed",
                flag_provider="internal",
                variants=[],
                audience={},
                primary_metric="none",
                minimum_sample_size=0,
                expected_runtime_days=0,
            ),
            launched_at=datetime.utcnow(),
            hypothesis_id="error",
            status="failed_to_launch",
            error_message="Max iterations exceeded",
        )

    def _parse_output(self, text: str, hypothesis: HypothesisRecord) -> ExecutorOutput:
        """Parse the agent's final JSON output and validate against ExecutorOutput."""
        try:
            clean = text.strip()
            if clean.startswith("```"):
                lines = clean.split("\n")
                clean = "\n".join(lines[1:-1])
            start = clean.find("{")
            end = clean.rfind("}") + 1
            data = json.loads(clean[start:end])

            # Coerce launched_at to datetime
            if "launched_at" in data and isinstance(data["launched_at"], str):
                try:
                    data["launched_at"] = datetime.fromisoformat(data["launched_at"].replace("Z", "+00:00"))
                except ValueError:
                    data["launched_at"] = datetime.utcnow()
            else:
                data["launched_at"] = datetime.utcnow()

            return ExecutorOutput(**data)

        except Exception as e:
            print(f"⚠️  Could not parse Executor output: {e}")
            return ExecutorOutput(
                experiment_id="parse_error",
                config=ExperimentConfig(
                    flag_name="parse_error",
                    flag_provider="internal",
                    variants=[],
                    audience={},
                    primary_metric="none",
                    minimum_sample_size=0,
                    expected_runtime_days=0,
                ),
                launched_at=datetime.utcnow(),
                hypothesis_id=f"rank-{hypothesis.rank}",
                status="failed_to_launch",
                error_message=f"Parse error: {str(e)[:200]}",
            )
