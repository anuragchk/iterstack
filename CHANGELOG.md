# Changelog

All notable changes to Iterstack will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Planned for Phase 4
- Run Manager with SQLite persistence
- Per-project YAML config system
- CLI commands (`iterstack run`, `iterstack runs list`)
- Real connector implementations (GA4, Mixpanel, Amplitude)

## [0.3.0] — 2026-05-07

### Added — full agent loop now runs end-to-end

**Planner Agent (`core/agents/planner.py`)**
- ReAct loop with `get_historical_experiments` tool
- Generates 3 ranked hypotheses per cycle with confidence levels
- Validates output against `PlannerOutput` Pydantic contract
- Mock historical experiment database with realistic past outcomes

**Executor Agent (`core/agents/executor.py`)**
- ReAct loop with `create_feature_flag` and `calculate_sample_size` tools
- Power analysis using two-proportion z-test (80% power, 5% significance)
- Internal mock flag provider — same interface real providers will implement
- Validates output against `ExecutorOutput` Pydantic contract

**Critic Agent (`core/agents/critic.py`)**
- ReAct loop with three tools: results, significance, guardrails
- Decision logic: ship_winner / kill_loser / extend_runtime / continue
- Statistical significance via two-proportion z-test
- Guardrail metric monitoring (revenue, session duration, support tickets)

**Human-in-the-loop gate**
- Console-based approval flow in `main.py`
- Reviews top hypothesis before any production change
- `--skip-hitl` flag for automated runs
- Rejection path documented (re-plan in production)

**End-to-end integration**
- `python main.py` runs Analyst → Planner → HITL → Executor → Critic
- `--analyst-only` flag for Phase 2 mode
- Full output showing each agent's reasoning and decisions

### Changed
- Renamed `platform/` → `iter_platform/` to avoid Python stdlib name collision
- Updated all imports across codebase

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
  - Agent skeletons for Planner, Executor, Critic, Synthesizer
  - LangGraph orchestration scaffold
  - Run Manager and Observability skeletons
  - FastAPI server scaffold
- Phase implementation guides (`docs/phases/phase3.md` through `phase7.md`)

## [0.1.0] — 2026-04-15

### Added
- Initial project structure
- Conceptual architecture and roadmap
- Phase 1 documentation
