# 🦌 Horns Code Agents

> **✨ This platform REPLACES AI Agents and Workflow Dashboard**
>
> All features from both platforms + 18 specialized testing agents + dual-mode scanning (URL + Code)

**Unified AI Testing & Workflow Platform**

Combines the power of specialized testing agents with visual workflow orchestration for comprehensive DevOps automation.

---

## 🔄 Migrating From?

- **From AI Agents?** You get all 5 agents PLUS 13 more + Web UI + Smart features → See [AI_AGENTS_MIGRATION.md](AI_AGENTS_MIGRATION.md)
- **From Workflow Dashboard?** You keep the visual builder PLUS 18 testing agents + Dual-mode scanning → See [WORKFLOW_DASHBOARD_MIGRATION.md](WORKFLOW_DASHBOARD_MIGRATION.md)

**Why consolidate?** See [PLATFORM_COMPARISON.md](PLATFORM_COMPARISON.md) and [CONSOLIDATION_PLAN.md](CONSOLIDATION_PLAN.md)

---

## Features

### 🔬 18 Specialized Testing Agents
- **Security** - Headers, TLS, CSP, HSTS, vulnerability scanning
- **Accessibility** - WCAG 2.1 compliance, axe-core integration
- **Performance** - Core Web Vitals, LCP, FCP, TTFB
- **API Contract** - OpenAPI/Swagger validation
- **Data Validation** - PII detection, schema validation
- **Privacy Scanner** - Cookie security, GDPR compliance
- **Dependency Risk** - Vulnerable dependency detection (NVD, OSV)
- **Compliance Auditor** - SOC2, PCI-DSS, HIPAA validation
- **IaC Scanner** - Terraform, Kubernetes, Docker security
- **Secret Scanner** - Credential detection, gitleaks integration
- **Source Code** - Multi-language static analysis (Semgrep, Bandit, Ruff)
- **AI Validator** - OWASP LLM Top 10, prompt injection testing
- And 6 more...

### 🎨 Visual Workflow Builder
- Drag-and-drop workflow design (2D/3D visualization)
- "Vibe Coding" - natural language → workflow generation
- Multi-model AI routing (Claude Opus/Sonnet/Haiku, Gemini Pro/Flash)
- Budget enforcement and cost tracking
- 75+ MCP tools integration
- Real-time security scanning during design

### 🚀 Key Capabilities
- **Smart Test Selection** - Git diff analysis → relevant agent selection
- **Continuous Monitoring** - Scheduled recurring scans with trend analysis
- **Self-Healing Scripts** - AI-powered locator healing (planned)
- **Cross-System Integration** - Jira, Slack, GitHub, PagerDuty
- **EU AI Act Compliance** - Built-in compliance reporting

## Architecture

**Microservice Design:**
- **agents-api** (FastAPI) - Python testing engine on port 9476
- **dashboard** (Next.js 16) - Visual workflow builder on ports 4847 (prod) / 4848 (dev)
- **Docker Compose** - Unified orchestration

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+ (for local development)
- Python 3.12+ (for local development)

### Production (Docker)
```bash
# Clone and configure
git clone <repo-url>
cd horns-code-agents
cp .env.example .env
# Edit .env with your API keys

# Start services
docker compose up -d

# Access
# Dashboard: http://localhost:4847
# API: http://localhost:9476
```

### Development (Hot Reload)
```bash
# Start with dev overrides
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# Access
# Dashboard: http://localhost:4848 (hot reload)
# API: http://localhost:9476 (hot reload)
```

## Usage

### 1. Standalone Scan
```bash
# Via API
curl -X POST http://localhost:9476/api/v1/scans \
  -H "X-API-Key: $HORNS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "target_url": "https://example.com",
    "agents": ["security", "accessibility", "performance"]
  }'
```

### 2. Via Dashboard
1. Open http://localhost:4847/scans
2. Enter target URL
3. Select agents (or use smart selection)
4. Run scan and view real-time results

### 3. Workflow Integration
1. Open http://localhost:4847/builder
2. Drag "Security Scan" node from Testing palette
3. Configure target and agents in property panel
4. Connect to workflow: Start → Scan → Condition → End
5. Execute and monitor via SSE streaming

## Configuration

See `.env.example` for all configuration options.

**Required:**
- `HORNS_API_KEY` - API authentication
- `HORNS_GEMINI_API_KEY` - AI enrichment (optional)
- `ANTHROPIC_API_KEY` - Claude models for workflow AI

**Optional Integrations:**
- `HORNS_JIRA_URL`, `HORNS_JIRA_TOKEN` - Issue creation
- `HORNS_SLACK_WEBHOOK_URL` - Notifications
- `HORNS_GITHUB_TOKEN` - PR comments

## Testing

```bash
# Python backend tests
docker compose run --rm agents-api pytest

# TypeScript type check
docker compose run --rm dashboard npm run type-check

# E2E tests
docker compose run --rm dashboard npx playwright test
```

## Documentation

- [Architecture](docs/architecture.md)
- [API Reference](docs/api-reference.md)
- [Deployment Guide](docs/deployment-guide.md)
- [Implementation Plan](PLAN.md)

## License

MIT

## Contributing

See implementation plan in `PLAN.md` for current roadmap and phases.
