# Changelog

All notable changes to Iterstack will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Planned for Phase 3
- Planner Agent — generates ranked experiment hypotheses
- Critic Agent — monitors live experiments
- Executor Agent — configures feature flags
- Mixpanel and Amplitude connectors

## [0.2.0] — 2026-04-30

### Added
- Three-layer platform architecture (engine, primitives, interfaces)
- `BaseConnector` abstract interface with full type hints
- `MockConnector` for local development and CI
- `GA4Connector`, `MixpanelConnector`, `AmplitudeConnector` stubs
- `AnalystAgent` with full ReAct loop using Claude Sonnet 4
- `detect_anomalies` deterministic Python tool
- Connector factory pattern in `main.py`
- Default platform configuration (`config/default.yaml`)
- Comprehensive test suite (12 tests, full pass)
- Architecture documentation
- Connector authoring guide
- **Full platform scaffolding for Phases 3-7:**
  - Pydantic contracts for all agent handoffs (`core/contracts/`)
  - `PlannerAgent`, `ExecutorAgent`, `CriticAgent`, `SynthesizerAgent` skeletons
  - LangGraph orchestration scaffold (`core/orchestration/graph.py`)
  - Run Manager skeleton (`platform/run_manager/`)
  - Observability tracer skeleton (`platform/observability/`)
  - FastAPI server scaffold (`api/`)
  - Dashboard placeholder (`dashboard/`)
- Phase implementation guides (`docs/phases/phase3.md` through `phase7.md`)

## [0.1.0] — 2026-04-15

### Added
- Initial project structure
- Conceptual architecture and roadmap
- Phase 1 documentation
