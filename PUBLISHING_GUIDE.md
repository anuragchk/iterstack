# Iterstack — Publishing & Launch Guide

This guide walks through pushing Iterstack to GitHub and announcing the launch on LinkedIn. Estimated time: 30 minutes.

---

## Step 1 — Create the GitHub repository

1. Go to [github.com/new](https://github.com/new)
2. Repository name: **`iterstack`**
3. Description:
   ```
   The iteration stack for AI-native Growth teams. Open-source platform for rapid experimentation — pluggable data sources, configurable workflows, and a multi-agent engine that compresses the loop from weeks to hours.
   ```
4. Visibility: **Public**
5. **Do NOT** initialize with README, .gitignore, or LICENSE (we have these already)
6. Click "Create repository"

---

## Step 2 — Push your local code

From inside your `iterstack_oss` folder:

```bash
git init
git add .
git commit -m "Initial release: Phase 2 — Analyst Agent + Connector Interface

Three-layer agentic AI platform for Growth teams.
- Pluggable connector interface (BaseConnector)
- Analyst Agent with ReAct loop using Claude Sonnet 4
- Mock connector for local development
- GA4 connector stub demonstrating extensibility
- Configurable workflow (config/default.yaml)
- Full test suite (12 passing)
- Architecture documentation"

git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/iterstack.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual GitHub username.

---

## Step 3 — Configure repository settings

Once pushed, set these on GitHub:

### About section (top right of repo page)
Click the gear icon next to "About" and set:

- **Description**: `The iteration stack for AI-native Growth teams. Open-source platform for rapid experimentation.`
- **Website**: (leave blank or add your LinkedIn)
- **Topics**: Add these tags (visibility boosters):
  ```
  experimentation-platform
  rapid-experimentation
  growth-engineering
  iteration-stack
  ab-testing
  conversion-optimization
  growth-platform
  multi-agent
  agentic-ai
  langgraph
  claude-api
  python
  open-source
  ```

### README badges
The README has badges for status, license, and Python version. They'll work automatically once the repo is public.

### Discussions
Settings → Features → enable **Discussions**. This gives the project a place for design conversations beyond issues.

### Actions
Settings → Actions → General → set "Workflow permissions" to "Read repository contents permission". The CI workflow will then run on every push.

---

## Step 4 — Create your first release

This makes the project look serious from day one.

1. On the repo page, click "Releases" (right sidebar)
2. Click "Create a new release"
3. Tag: `v0.2.0`
4. Title: `v0.2.0 — Analyst Agent + Connector Interface`
5. Description:
   ```markdown
   First public release of Iterstack — an open-source agentic AI platform for Growth teams.

   ## What's included

   - Three-layer platform architecture (engine, primitives, interfaces)
   - `BaseConnector` interface for pluggable data sources
   - `MockConnector` for local development
   - `GA4Connector` stub demonstrating extensibility
   - `AnalystAgent` with full ReAct loop using Claude Sonnet 4
   - Deterministic anomaly detection tool
   - Configurable workflow via `config/default.yaml`
   - Full test suite (12 tests, all passing)
   - Architecture documentation and connector authoring guide

   ## Quickstart

   ```bash
   git clone https://github.com/YOUR_USERNAME/iterstack.git
   cd iterstack
   ./scripts/setup.sh
   # Add your ANTHROPIC_API_KEY to .env
   python main.py
   ```

   ## What's next

   See [ROADMAP.md](ROADMAP.md). Phase 3 adds the Planner, Critic, and Executor agents.

   ## Get involved

   - Star the repo to follow progress
   - Open an issue with feedback or feature requests
   - Submit a PR — see [CONTRIBUTING.md](CONTRIBUTING.md)
   ```
6. Click "Publish release"

---

## Step 5 — Update your repo URL everywhere

In the README and other docs, replace `anuragchouksey` with your actual GitHub username if different. Use find-and-replace:

```bash
# Mac/Linux
grep -rl "anuragchouksey" . | xargs sed -i '' 's/anuragchouksey/YOUR_USERNAME/g'
```

Then commit and push:

```bash
git add .
git commit -m "Update repo URLs"
git push
```

---

## Step 6 — Launch on LinkedIn

Wait until your repo has at least 5 stars (ask a few friends/colleagues to star it first — gives social proof). Then publish your launch post.

### The post

```
I spent 3 years running Growth engineering at Thrive Market.

We scaled membership from 900K to 1.6M+. We ran hundreds of experiments. And the thing that slowed us down most wasn't engineering capacity.

It was the loop.

Observe metric → form hypothesis → design experiment → get alignment → configure → monitor → synthesize results → repeat.

Every step had handoffs. Every handoff added days.

So I'm building Iterstack — an open-source platform that gives Growth teams the infrastructure to run that loop end-to-end.

Three layers, by design:

→ Pluggable data connectors. Bring your own source — GA4, Mixpanel, Amplitude, custom warehouse. The platform doesn't care which.

→ Configurable workflow engine. Teams define which steps run, what thresholds matter, where humans approve. All YAML, no code.

→ Run management + observability. Every execution logged with full traces, token costs, and stakeholder summaries. Auditable from day one.

Under the hood, a multi-agent architecture handles the reasoning: anomaly detection, hypothesis generation, experiment configuration, result evaluation, summary writing. With human approval gates before anything touches production.

Phase 2 just shipped — the connector interface and the first agent. Phases 3 through 7 are scaffolded with public implementation plans. Building the rest in the open.

🔗 github.com/YOUR_USERNAME/iterstack

#growthengineering #experimentationplatform #opensource
```

### Post timing
- **Best day**: Tuesday or Wednesday morning (US time)
- **Best time**: 9–11am in your audience's timezone
- **Avoid**: Mondays (overwhelmed inboxes), Fridays (low engagement)

### After posting
- Reply to every comment in the first 2 hours (LinkedIn's algorithm rewards engagement)
- Don't post anything else for 48 hours (don't dilute the algorithm boost)
- Tag relevant people only if they actually care — don't tag-spam

---

## Step 7 — Update your LinkedIn profile

Add the GitHub URL to:

1. **Headline**: already mentions Iterstack (OSS) — leave as is
2. **Summary**: Add `→ github.com/YOUR_USERNAME/iterstack` near the Iterstack description
3. **ServiceKa Labs experience entry**: Replace the placeholder URL with the real one

---

## Step 8 — Build-in-public cadence

This is what compounds. Post weekly progress updates:

| Week | Post topic |
|------|-----------|
| Launch week | The launch announcement above |
| Week 2 | "Why I chose multi-agent over single-agent — 3 lessons" |
| Week 3 | "Pluggable connectors: how I built for extensibility from day one" |
| Week 4 | "Phase 3 ships: meet the Planner Agent" |
| Week 5 | "Why human-in-the-loop is a feature, not a limitation" |
| Week 6 | "Run management & observability — making AI agents production-ready" |

Each post drives stars, profile views, and inbound conversations.

---

## Metrics to watch

- **GitHub stars** — primary vanity metric, but it matters
- **Repo views** — Insights tab on GitHub
- **LinkedIn profile views** — should spike after each post
- **Inbound messages** — quality matters more than quantity
- **Recruiter views** — visible in LinkedIn's "who viewed your profile"

---

## Red flags to avoid

❌ Don't ask people to "please star my repo" in DMs — it reads desperate
❌ Don't post the same thing on every platform with no adaptation
❌ Don't claim the project does things it doesn't yet do
❌ Don't apologize for it being early — frame it as actively shipping

---

## Green flags to lean into

✅ Show your work — architecture diagrams, code excerpts, design decisions
✅ Own the limitations honestly — "Phase 2 done, Phase 3 in progress"
✅ Engage with comments thoughtfully, especially technical ones
✅ Build a small ritual — weekly progress posts at the same time
✅ Connect it back to your Thrive Market experience — credibility anchor

---

You're ready to ship. Push the code, publish the post, and let the project do the talking.
