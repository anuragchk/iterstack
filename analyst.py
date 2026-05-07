"""
core/agents/analyst.py

Analyst Agent — first agent in the Iterstack platform loop.

Responsibilities:
  - Fetch funnel data via a connector (any connector, it doesn't care which)
  - Detect anomalies
  - Output a structured signal for the Planner Agent

Key platform design decision:
  The agent receives a BaseConnector instance, not a specific data source.
  This is Dependency Injection — the agent's behavior is controlled
  from outside, not hardcoded inside. Swap the connector in config,
  the agent runs identically.

Interview talking point:
  "The Analyst Agent doesn't import MockConnector or GA4Connector.
   It depends on BaseConnector. That one decision is what makes
   the platform extensible without touching agent code."
"""

import os
import json
import anthropic
from dotenv import load_dotenv

from platform.connectors.base import BaseConnector, FunnelReport
from core.agents.tools.anomaly_detection import detect_anomalies

load_dotenv()

# ── Tool definitions sent to Claude ──────────────────────────────────────────
# These are what the LLM reads to decide when and how to call each tool.
# The descriptions are critical — bad descriptions = wrong tool calls.

TOOLS = [
    {
        "name": "get_funnel_data",
        "description": (
            "Fetches this week's conversion funnel data from the connected data source. "
            "Returns metrics for all funnel steps including current vs previous week "
            "rates broken down by segment (mobile/desktop). "
            "Call this first before running anomaly detection."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "step": {
                    "type": "string",
                    "description": (
                        "Optional. Specific funnel step to fetch: "
                        "landing_page, signup, checkout, or activation. "
                        "Omit to fetch all steps."
                    )
                }
            },
            "required": []
        }
    },
    {
        "name": "detect_anomalies",
        "description": (
            "Analyzes funnel data to find significant week-over-week conversion drops. "
            "Returns a ranked list of anomalies sorted by severity (critical > high > medium). "
            "Call this after get_funnel_data with the report you received."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "funnel_data_json": {
                    "type": "string",
                    "description": "The funnel report as a JSON string from get_funnel_data"
                }
            },
            "required": ["funnel_data_json"]
        }
    }
]

SYSTEM_PROMPT = """You are the Analyst Agent in the Iterstack platform.

Your job: analyze conversion funnel data and identify the most critical anomalies.

Follow this exact sequence:
1. Call get_funnel_data to fetch this week's metrics
2. Call detect_anomalies with the data you received
3. Analyze the results and identify the top 1-2 most critical issues
4. Output ONLY a valid JSON object — no prose, no markdown, no explanation

Output schema (strict — Planner Agent depends on this contract):
{
  "anomalies": [
    {
      "step": "funnel step name",
      "segment": "overall | mobile | desktop",
      "drop_pct": <number>,
      "severity": "critical | high | medium",
      "current_rate": <number>,
      "previous_rate": <number>,
      "summary": "one sentence plain English description"
    }
  ],
  "report_date": "<date string>",
  "data_source": "<connector source name>",
  "top_priority": "single most important anomaly to address, in plain English"
}

Include only the top 2 anomalies maximum. Quality over quantity."""


class AnalystAgent:
    """
    Analyst Agent — detects funnel anomalies and outputs structured signals.

    Usage:
        connector = MockConnector()
        agent = AnalystAgent(connector)
        signal = agent.run()
        # signal is a dict ready for the Planner Agent
    """

    def __init__(self, connector: BaseConnector):
        """
        Args:
            connector: any BaseConnector implementation.
                       Injected from outside — agent doesn't choose its data source.
        """
        self.connector = connector
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self._cached_report = None  # store fetched report for tool calls

    def run(self) -> dict:
        """
        Run the Analyst Agent to completion using the ReAct loop.

        Returns:
            Structured anomaly signal dict for the Planner Agent.
            Always returns a dict — never raises on agent errors.
        """
        print(f"\n{'='*50}")
        print(f"🔍 Analyst Agent starting")
        print(f"   Data source: {self.connector.source_name}")
        print(f"{'='*50}\n")

        # validate connector before starting
        if not self.connector.validate_connection():
            return {"error": f"Connector {self.connector.source_name} failed validation"}

        messages = [
            {
                "role": "user",
                "content": (
                    "Analyze this week's conversion funnel. "
                    "Find the most critical anomalies and return your structured signal."
                )
            }
        ]

        # ── ReAct loop ────────────────────────────────────────────────────────
        # Runs until the agent produces a final answer (stop_reason == "end_turn")
        # or hits an unexpected state.
        max_iterations = 6  # safety limit — prevents infinite loops
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages
            )

            # ── Agent wants to call a tool ────────────────────────────────────
            if response.stop_reason == "tool_use":
                tool_calls = [b for b in response.content if b.type == "tool_use"]
                tool_results = []

                for tool_call in tool_calls:
                    result = self._execute_tool(tool_call.name, tool_call.input)

                    print(f"  → Tool: {tool_call.name}")
                    if "error" not in result:
                        # print a brief summary, not the full result
                        summary = self._summarize_result(tool_call.name, result)
                        print(f"    {summary}\n")

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": json.dumps(result)
                    })

                # append agent response + tool results to history
                messages.append({"role": "assistant", "content": response.content})
                messages.append({"role": "user", "content": tool_results})

            # ── Agent is done ─────────────────────────────────────────────────
            elif response.stop_reason == "end_turn":
                final_text = next(
                    (b.text for b in response.content if hasattr(b, "text")), ""
                )
                print("✅ Analyst Agent complete\n")
                return self._parse_output(final_text)

            else:
                print(f"⚠️  Unexpected stop reason: {response.stop_reason}")
                break

        print("⚠️  Analyst Agent hit max iterations")
        return {"error": "max_iterations_exceeded"}

    def _execute_tool(self, name: str, inputs: dict) -> dict:
        """
        Execute a tool call from the agent.
        Bridges the LLM's tool call to real Python functions.
        """
        if name == "get_funnel_data":
            step = inputs.get("step")
            report = self.connector.get_funnel_data(step=step)
            self._cached_report = report  # cache for detect_anomalies call

            # serialize FunnelReport to dict for the LLM
            return {
                "report_date": report.report_date,
                "source": report.source,
                "funnel_steps": [
                    {
                        "step": s.step,
                        "current_rate": s.current_rate,
                        "previous_rate": s.previous_rate,
                        "current_visitors": s.current_visitors,
                        "current_conversions": s.current_conversions,
                        "segments": s.segments
                    }
                    for s in report.funnel_steps
                ]
            }

        elif name == "detect_anomalies":
            # parse the JSON string back to a dict, then run detection
            try:
                funnel_data = json.loads(inputs["funnel_data_json"])
            except (json.JSONDecodeError, KeyError):
                # fallback: use cached report if JSON parse fails
                if self._cached_report:
                    return detect_anomalies(self._cached_report)
                return {"error": "Could not parse funnel data"}

            # reconstruct FunnelReport from dict for the tool
            from platform.connectors.base import FunnelReport, FunnelStep
            report = FunnelReport(
                report_date=funnel_data.get("report_date", ""),
                source=funnel_data.get("source", ""),
                funnel_steps=[
                    FunnelStep(
                        step=s["step"],
                        current_rate=s["current_rate"],
                        previous_rate=s["previous_rate"],
                        current_visitors=s["current_visitors"],
                        current_conversions=s["current_conversions"],
                        segments=s.get("segments", {})
                    )
                    for s in funnel_data.get("funnel_steps", [])
                ]
            )
            return detect_anomalies(report)

        else:
            return {"error": f"Unknown tool: {name}"}

    def _summarize_result(self, tool_name: str, result: dict) -> str:
        """Brief human-readable summary for console output."""
        if tool_name == "get_funnel_data":
            steps = len(result.get("funnel_steps", []))
            return f"Fetched {steps} funnel steps from {result.get('source', 'unknown')}"
        elif tool_name == "detect_anomalies":
            count = len(result) if isinstance(result, list) else 0
            return f"Found {count} anomalies"
        return str(result)[:80]

    def _parse_output(self, text: str) -> dict:
        """
        Parse the agent's final text output as JSON.
        Extracts JSON even if wrapped in markdown code blocks.
        """
        try:
            # strip markdown code fences if present
            clean = text.strip()
            if clean.startswith("```"):
                lines = clean.split("\n")
                clean = "\n".join(lines[1:-1])

            # find JSON object boundaries
            start = clean.find("{")
            end = clean.rfind("}") + 1
            if start == -1:
                raise ValueError("No JSON object found in output")

            return json.loads(clean[start:end])

        except (json.JSONDecodeError, ValueError) as e:
            print(f"⚠️  Could not parse agent output as JSON: {e}")
            return {"raw_output": text, "parse_error": True}
