# Iterstack Roadmap

This is a living document. Phases ship incrementally — each delivers something usable.

---

## Phase 1 — Foundations & Architecture ✅ Complete

Conceptual design, multi-agent architecture, and platform layering decisions.

**Outcomes**
- Three-layer platform architecture defined (engine, primitives, interfaces)
- Five agents specified with clear input/output contracts
- Human-in-the-loop checkpoints designed into the flow
- Tech stack chosen: Python, LangGraph, Claude API, FastAPI, React

---

## Phase 2 — Analyst Agent + Connector Interface ✅ Complete

The first running agent, plus the platform foundation that makes everything else extensible.

**Shipped**
- `BaseConnector` abstract interface — the platform's most important contract
- `MockConnector` for local development and CI
- `GA4Connector`, `MixpanelConnector`, `AmplitudeConnector` stubs
- `AnalystAgent` with full ReAct loop
- `detect_anomalies` deterministic tool
- Connector factory pattern in `main.py`
- 12 passing tests covering interface, connector, and detection logic
- Default platform configuration in `config/default.yaml`
- **Full architecture scaffolded** — Pydantic contracts, agent skeletons, orchestration graph, run manager, observability layer, API routes — all designed, ready for implementation

---

## Phase 3 — Planner + Critic + Executor Agents 🚧 In Progress

Complete the core agent engine. After this phase, the full experimentation loop runs end-to-end.

**Plan**
- `PlannerAgent` — takes Analyst signal, generates ranked experiment hypotheses
- `CriticAgent` — monitors live experiments, evaluates statistical significance, flags early winners/losers
- `ExecutorAgent` — configures feature flags, defines audience segmentation, sets success metrics
- Structured handoff contracts between all agents (formalized as Pydantic schemas)
- Mixpanel and Amplitude connector implementations
- Integration tests covering full agent chain

---

## Phase 4 — Run Manager + Config System 📋 Planned

Transform the project from a script into a true platform.

**Plan**
- `RunManager` — every execution gets a unique run ID, full agent trace logging, status tracking
- Run history persistence (SQLite by default, configurable)
- Config loader supporting per-project YAML configurations
- Token usage and cost tracking per run
- CLI commands: `iterstack run`, `iterstack runs list`, `iterstack runs show <id>`

---

## Phase 5 — Synthesizer + Observability + LangGraph Orchestration 📋 Planned

Production-grade observability and full workflow orchestration.

**Plan**
- `SynthesizerAgent` — Slack/Notion-ready stakeholder summaries
- LangGraph wiring for the full multi-agent workflow
- Observability layer: per-agent latency, token cost, error traces
- HITL approval channel: console, Slack webhook, email
- Reflection loop in Critic Agent

---

## Phase 6 — REST API + Dashboard 📋 Planned

Make the platform accessible to teams who aren't engineers.

**Plan**
- FastAPI server: `POST /runs`, `GET /runs/{id}`, `POST /runs/{id}/approve`
- React dashboard: run history viewer, agent trace inspector, HITL approval UI
- Authentication and multi-tenant isolation
- Webhook callbacks for run lifecycle events

---

## Phase 7 — Production Hardening + Connector Ecosystem 📋 Planned

Make the platform production-ready and grow the connector library.

**Plan**
- Production-grade error handling, retries, and rate limiting
- Connector ecosystem expansion: Heap, Snowflake, BigQuery, custom REST
- Feature flag service integrations: LaunchDarkly, Statsig, GrowthBook
- Deployment guides: Docker, Kubernetes, AWS Lambda
- Performance benchmarks and tuning guide

---

## Versioning

Iterstack follows semantic versioning. Phase completion roughly maps to:
- Phase 2 → v0.2.x
- Phase 3 → v0.3.x
- Phase 5 → v0.5.x
- Phase 6 → v0.6.x
- Phase 7 → v1.0.0 (production-ready)

---

## How to influence the roadmap

- Open an issue with the `roadmap` label
- Discuss in [GitHub Discussions](https://github.com/anuragchouksey/iterstack/discussions)
- Submit a PR — implementation is the strongest argument
