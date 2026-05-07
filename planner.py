"""
core/agents/planner.py

Planner Agent — second agent in the Iterstack platform loop.

Responsibilities:
  - Take an AnalystSignal as input
  - Generate ranked experiment hypotheses
  - Use historical experiment patterns to score confidence
  - Output structured PlannerOutput for the HITL gate
"""

import os
import json
import anthropic
from dotenv import load_dotenv

from core.contracts.analyst import AnalystSignal
from core.contracts.planner import PlannerOutput
from core.agents.tools.experiment_history import get_historical_experiments

load_dotenv()


TOOLS = [
    {
        "name": "get_historical_experiments",
        "description": (
            "Looks up historical experiments addressing similar funnel anomalies. "
            "Returns past experiments with type, win/loss outcome, and observed lift. "
            "Use this to ground hypothesis generation in past learnings."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "step": {"type": "string", "description": "Funnel step name"},
                "segment": {"type": "string", "description": "Segment name"},
            },
            "required": ["step"],
        },
    }
]


SYSTEM_PROMPT = """You are the Planner Agent in the Iterstack platform.

Your job: take an anomaly signal and generate ranked experiment hypotheses
that could recover the lost conversion or capture additional value.

Process:
1. For the top anomaly, look up historical experiments via get_historical_experiments
2. Generate 3 candidate hypotheses grounded in those historical patterns
3. Rank them by confidence × expected impact
4. Provide clear rationale per hypothesis

Output ONLY a valid JSON object — no prose, no markdown, no explanation.

Output schema (strict — Executor depends on this contract):
{
  "hypotheses": [
    {
      "rank": 1,
      "title": "Short hypothesis title",
      "rationale": "Why this hypothesis given the anomaly + historical data",
      "expected_impact": "+3-5% mobile conversion",
      "confidence": "high",
      "experiment_config_hint": {
        "type": "form_simplification",
        "audience": "mobile",
        "primary_metric": "checkout_completion_rate",
        "guardrail_metrics": ["overall_revenue", "session_duration"]
      }
    }
  ],
  "context_anomaly": "checkout/mobile -21.2%",
  "reasoning_summary": "Plain English summary"
}

Generate exactly 3 hypotheses, ranked 1-3."""


class PlannerAgent:
    """Planner Agent — generates ranked experiment hypotheses."""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    def run(self, signal: AnalystSignal) -> PlannerOutput:
        if not signal.anomalies:
            print("⚠️  No anomalies — Planner has nothing to plan")
            return PlannerOutput(
                hypotheses=[],
                context_anomaly="none",
                reasoning_summary="No anomalies detected.",
            )

        print(f"\n{'='*50}")
        print(f"🧠 Planner Agent starting")
        print(f"   Top anomaly: {signal.top_priority}")
        print(f"{'='*50}\n")

        top = signal.anomalies[0]
        user_message = (
            f"Generate ranked hypotheses for this anomaly:\n\n"
            f"Step: {top.step}\n"
            f"Segment: {top.segment}\n"
            f"Drop: {top.drop_pct}% (severity: {top.severity})\n"
            f"Current rate: {top.current_rate}\n"
            f"Previous rate: {top.previous_rate}\n\n"
            f"Look up historical experiments first, then generate 3 ranked hypotheses."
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
                    if tool_call.name == "get_historical_experiments":
                        result = get_historical_experiments(**tool_call.input)
                    else:
                        result = {"error": f"Unknown tool: {tool_call.name}"}
                    count = len(result) if isinstance(result, list) else 0
                    print(f"    Found {count} historical experiments\n")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": json.dumps(result),
                    })
                messages.append({"role": "assistant", "content": response.content})
                messages.append({"role": "user", "content": tool_results})

            elif response.stop_reason == "end_turn":
                final_text = next((b.text for b in response.content if hasattr(b, "text")), "")
                print("✅ Planner Agent complete\n")
                return self._parse_output(final_text, top)

            else:
                break

        print("⚠️  Planner Agent hit max iterations")
        return PlannerOutput(
            hypotheses=[],
            context_anomaly=f"{top.step}/{top.segment}",
            reasoning_summary="Planner exceeded max iterations.",
        )

    def _parse_output(self, text: str, top) -> PlannerOutput:
        try:
            clean = text.strip()
            if clean.startswith("```"):
                lines = clean.split("\n")
                clean = "\n".join(lines[1:-1])
            start = clean.find("{")
            end = clean.rfind("}") + 1
            data = json.loads(clean[start:end])
            return PlannerOutput(**data)
        except Exception as e:
            print(f"⚠️  Could not parse Planner output: {e}")
            return PlannerOutput(
                hypotheses=[],
                context_anomaly=f"{top.step}/{top.segment}",
                reasoning_summary=f"Parse error: {str(e)[:200]}",
            )
