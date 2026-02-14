# Platform Comparison: Horns Code Agents vs Workflow Dashboard vs AI Agents

**Comparison Date**: 2026-02-13
**Platforms Analyzed**: 3

---

## Executive Summary

| Platform | Primary Purpose | Architecture | Agent Count | Primary Use Case |
|----------|----------------|--------------|-------------|------------------|
| **Horns Code Agents** | Security testing platform with dual-mode scanning | Next.js + FastAPI | 18 agents | Security scanning (URL + Code) |
| **Workflow Dashboard** | AI workflow orchestration & automation | Next.js only | 0 (uses MCP tools) | Visual workflow building |
| **AI Agents** | Python testing framework & CLI | Python CLI + FastAPI | 5 agents | DevOps automation & CI/CD |

---

## 1. Horns Code Agents (Current Project)

### Overview
**Location**: `/home/horns/horns-code-agents/`
**Version**: 0.2.0
**Built**: February 2026 (5 phases complete)

### Architecture
```
┌─────────────────────────────────────────┐
│    Next.js Dashboard (Port 4847)        │
│  ┌────────────────────────────────────┐ │
│  │ Visual Builder                     │ │
│  │ Scan Management                    │ │
│  │ Smart Test Selection               │ │
│  │ Scheduled Scans                    │ │
│  └────────────────────────────────────┘ │
└─────────────────┬───────────────────────┘
                  │ HTTP/SSE
┌─────────────────▼───────────────────────┐
│  FastAPI Backend (Port 9476)            │
│  ┌────────────────────────────────────┐ │
│  │ 18 Testing Agents                  │ │
│  │  - 15 URL agents (browser/http)    │ │
│  │  - 3 Code agents (local/fs)        │ │
│  │ REST API v1                        │ │
│  │ SSE Streaming                      │ │
│  └────────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

### Key Features
✅ **Dual Scanning Modes**:
- **URL Scanning**: Live application testing with browser automation
- **Code Scanning**: Static code analysis with filesystem access

✅ **18 Specialized Agents**:
- Security Scanner (HTTPS, headers, CSP, HSTS)
- Accessibility Auditor (WCAG 2.1)
- Performance Monitor (Core Web Vitals)
- API Contract Validator (OpenAPI/Swagger)
- Data Validator (PII detection)
- Privacy Scanner (GDPR compliance)
- Compliance Auditor (SOC2, PCI-DSS)
- Dependency Risk Analyzer (vulnerability detection)
- AI Validator (OWASP LLM Top 10)
- **Source Code Analyzer** (Semgrep, Bandit, Ruff)
- **Secret Scanner** (detect-secrets, gitleaks)
- **IaC Scanner** (Terraform, K8s, Docker)
- Visual Regression Tester
- Drift Detector
- Cost Optimizer
- API Deprecation Detector
- Incident Responder
- Chaos Engineer

✅ **Smart Features**:
- Git diff analysis → Intelligent agent recommendations
- Scheduled scans (hourly/daily/weekly/monthly)
- Priority & confidence scoring
- Real-time SSE progress streaming

✅ **Integration**:
- Workflow builder nodes (horns_scan node type)
- API proxy routes for security
- Zustand state management
- TypeScript type safety

### Technology Stack
- **Frontend**: Next.js 16, React 19, TypeScript, Tailwind CSS
- **Backend**: Python 3.12, FastAPI, Pydantic
- **Browser**: Playwright (headless Chrome)
- **State**: Zustand
- **Deployment**: Docker Compose

### Strengths
1. **Comprehensive testing**: 18 agents covering security, accessibility, performance, compliance
2. **Dual-mode scanning**: Can test both live apps AND source code
3. **Smart automation**: Git diff analysis, scheduled scans
4. **Production-ready**: Full API, auth, rate limiting, health checks
5. **Modern stack**: Next.js 16 (App Router), React 19, TypeScript

### Weaknesses
1. **Code scanning requires volume mounts**: Users must configure Docker volumes
2. **AI not configured by default**: Gemini API key optional
3. **No CLI**: Web UI only (backend has API but no CLI wrapper)
4. **Recent build**: Less battle-tested than other platforms

### Use Cases
- Pre-deployment security scans
- Continuous monitoring (scheduled scans)
- Pull request validation (git diff → agent recommendations)
- Compliance audits (SOC2, PCI-DSS, GDPR)
- Code security analysis (secrets, vulnerabilities)

---

## 2. Workflow Dashboard

### Overview
**Location**: `/home/horns/workflow-dashboard/`
**Version**: 0.1.0
**GitHub**: https://github.com/holburn-hornssentinel/workflow-dashboard

### Architecture
```
┌─────────────────────────────────────────┐
│    Next.js Application (Port 3004)      │
│  ┌────────────────────────────────────┐ │
│  │ Visual Workflow Builder            │ │
│  │  - Drag & drop canvas              │ │
│  │  - 7 node types                    │ │
│  │  - 2D/3D visualization             │ │
│  │                                    │ │
│  │ "Vibe Coding"                      │ │
│  │  - Natural language → Workflow     │ │
│  │                                    │ │
│  │ Security Scanner                   │ │
│  │  - Real-time vulnerability scan    │ │
│  │  - CWE references                  │ │
│  │                                    │ │
│  │ Multi-Model Router                 │ │
│  │  - Gemini Flash (simple)           │ │
│  │  - Claude Sonnet (moderate)        │ │
│  │  - Claude Opus (complex)           │ │
│  │                                    │ │
│  │ QA Test Agent (Playwright)         │ │
│  │  - UI testing + Gemini Vision      │ │
│  │                                    │ │
│  │ MCP Tools (75+ tools)              │ │
│  │  - File system, Git, APIs, web     │ │
│  └────────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

### Key Features
✅ **Visual Workflow Builder**:
- Drag-and-drop canvas (2D/3D)
- 7 node types: Input, Output, AI Agent, API Call, Transform, Conditional, Loop
- Export/import workflows
- Version control integration

✅ **"Vibe Coding"**:
- Natural language → Workflow generation
- Example: "Create an email workflow" → AI generates nodes

✅ **Security Scanner**:
- Real-time vulnerability detection
- CWE-78 (Command Injection)
- CWE-22 (Path Traversal)
- CWE-798 (Hardcoded Credentials)
- Integrated into builder (not separate tool)

✅ **Multi-Model Router**:
- Intelligent routing based on task complexity
- Cost optimization:
  - Simple tasks → Gemini Flash ($0.10/1M tokens)
  - Moderate tasks → Claude Sonnet ($3/1M tokens)
  - Complex reasoning → Claude Opus ($15/1M tokens)
- Budget enforcement (daily/weekly/monthly limits)

✅ **QA Test Agent**:
- Playwright browser automation
- Gemini Vision AI validation
- Screenshot capture for visual regression
- 88.9% automated test coverage

✅ **MCP Tools Integration**:
- 75+ tools via Model Context Protocol
- File system operations
- Git operations
- API calls
- Web scraping

### Technology Stack
- **Frontend**: Next.js, React, TypeScript, Tailwind CSS
- **AI Models**: Claude (Anthropic), Gemini (Google)
- **Testing**: Playwright, Gemini Vision
- **Tools**: MCP (Model Context Protocol)
- **Deployment**: Docker

### Strengths
1. **Visual workflow building**: Best-in-class drag-and-drop interface
2. **Cost optimization**: Multi-model routing saves money
3. **Vibe coding**: Natural language to workflow is unique
4. **Integrated security**: Real-time vulnerability detection as you build
5. **MCP integration**: 75+ tools out of the box
6. **Permission system**: Human-in-the-loop for risky operations

### Weaknesses
1. **No dedicated testing agents**: Uses generic MCP tools, not specialized agents
2. **No code scanning**: Only workflow-level security, not code analysis
3. **Single-app focus**: Designed for building workflows, not testing external apps
4. **No REST API**: UI-only, no programmatic access

### Use Cases
- Building AI workflows visually
- Prototyping AI agents quickly ("vibe coding")
- Cost-conscious AI development (multi-model routing)
- Workflow automation with human oversight
- UI testing for web applications

---

## 3. AI Agents (Original Horns Framework)

### Overview
**Location**: `/home/horns/ai-agents/`
**Language**: Python 3.12+
**Architecture**: CLI + FastAPI

### Architecture
```
┌─────────────────────────────────────────┐
│    CLI (horns-agents command)           │
│  ┌────────────────────────────────────┐ │
│  │ scan                               │ │
│  │ list                               │ │
│  │ serve                              │ │
│  │ report                             │ │
│  └────────────────────────────────────┘ │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│  Python Agent Framework                 │
│  ┌────────────────────────────────────┐ │
│  │ 5 Core Agents                      │ │
│  │  - security                        │ │
│  │  - performance                     │ │
│  │  - accessibility                   │ │
│  │  - api_contract                    │ │
│  │  - data_validation                 │ │
│  │                                    │ │
│  │ Coming Soon:                       │ │
│  │  - privacy_scanner                 │ │
│  │  - visual_regression               │ │
│  │  - compliance_auditor              │ │
│  │  - dependency_risk                 │ │
│  └────────────────────────────────────┘ │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│  FastAPI Web Dashboard (Port 8000)      │
│  ┌────────────────────────────────────┐ │
│  │ POST /api/scan                     │ │
│  │ GET /api/scan/{id}                 │ │
│  │ GET /api/reports                   │ │
│  │ GET /docs                          │ │
│  └────────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

### Key Features
✅ **CLI-First Design**:
```bash
# Scan with single agent
horns-agents scan https://example.com --agents security

# Multi-agent scan
horns-agents scan https://example.com \
  --agents security,performance,accessibility \
  --format html \
  --output ./reports
```

✅ **5 Core Agents**:
1. **security**: Security headers, TLS, CSP, HSTS
2. **performance**: Core Web Vitals (LCP, FCP, TTFB)
3. **accessibility**: WCAG 2.1 compliance
4. **api_contract**: OpenAPI/Swagger validation
5. **data_validation**: PII detection, schema validation

✅ **CI/CD Integration**:
- GitHub Actions workflow
- Slack notifications
- Report generation (JSON, Markdown, HTML)

✅ **Web Dashboard**:
- FastAPI-based API
- Scan management
- Report viewing

### Technology Stack
- **Language**: Python 3.12+
- **Framework**: FastAPI (web), Click (CLI)
- **Browser**: Playwright
- **AI**: Optional Gemini integration
- **Deployment**: Docker

### Strengths
1. **CLI-first**: Easy to integrate into scripts and CI/CD
2. **Lightweight**: Python-only, no frontend complexity
3. **CI/CD ready**: GitHub Actions, Slack integration built-in
4. **Simple**: Focused on core testing agents
5. **Flexible output**: JSON, Markdown, HTML reports

### Weaknesses
1. **Limited agents**: Only 5 agents (vs 18 in Horns Code Agents)
2. **No UI**: Web dashboard is minimal, no visual builder
3. **No code scanning**: URL-only testing
4. **No smart features**: No git diff analysis, no scheduled scans
5. **Early stage**: Many agents marked "Coming Soon"

### Use Cases
- CI/CD pipeline integration
- Command-line testing
- Automated security scans
- DevOps workflows
- Lightweight testing without UI

---

## Side-by-Side Comparison

### Feature Matrix

| Feature | Horns Code Agents | Workflow Dashboard | AI Agents |
|---------|-------------------|-------------------|-----------|
| **Architecture** | Next.js + FastAPI | Next.js only | Python CLI + FastAPI |
| **Agent Count** | 18 | 0 (uses MCP) | 5 |
| **URL Scanning** | ✅ | ❌ | ✅ |
| **Code Scanning** | ✅ | ❌ | ❌ |
| **Visual Workflow Builder** | ✅ (integrated) | ✅ (primary) | ❌ |
| **CLI** | ❌ | ❌ | ✅ |
| **Web UI** | ✅ Full dashboard | ✅ Full app | ✅ Minimal |
| **Real-time Streaming** | ✅ SSE | ✅ SSE | ❌ |
| **Smart Test Selection** | ✅ Git diff | ❌ | ❌ |
| **Scheduled Scans** | ✅ Hourly/Daily/Weekly/Monthly | ❌ | ❌ |
| **Multi-Model Routing** | ❌ | ✅ | ❌ |
| **"Vibe Coding"** | ❌ | ✅ | ❌ |
| **Security Scanner** | ✅ (dedicated agents) | ✅ (workflow-level) | ✅ (agent) |
| **Accessibility Testing** | ✅ | ❌ | ✅ |
| **Performance Testing** | ✅ | ❌ | ✅ |
| **API Contract Validation** | ✅ | ❌ | ✅ |
| **Source Code Analysis** | ✅ (Semgrep, Bandit) | ❌ | ❌ |
| **Secret Detection** | ✅ (gitleaks, detect-secrets) | ❌ | ❌ |
| **IaC Scanning** | ✅ (Terraform, K8s, Docker) | ❌ | ❌ |
| **AI Validator** | ✅ (OWASP LLM Top 10) | ❌ | ❌ |
| **CI/CD Integration** | ⚠️ (API-based) | ❌ | ✅ GitHub Actions |
| **Budget Enforcement** | ❌ | ✅ Daily/Weekly/Monthly | ❌ |
| **Permission System** | ⚠️ API key only | ✅ Human-in-the-loop | ❌ |
| **MCP Tools** | ❌ | ✅ 75+ tools | ❌ |
| **QA Test Agent** | ❌ | ✅ Playwright + Gemini Vision | ❌ |
| **REST API** | ✅ Full v1 API | ❌ | ✅ Minimal API |
| **Docker Support** | ✅ Full | ✅ Full | ✅ Full |
| **TypeScript** | ✅ Full type safety | ✅ | ❌ Python only |
| **Report Formats** | JSON, HTML, Markdown, SARIF, CSV | N/A | JSON, Markdown, HTML |

---

## Technology Stack Comparison

### Frontend

| Platform | Framework | Version | UI Framework | State Management |
|----------|-----------|---------|--------------|------------------|
| Horns Code Agents | Next.js | 16 (App Router) | React 19 | Zustand |
| Workflow Dashboard | Next.js | Latest | React | Custom |
| AI Agents | FastAPI | Latest | Minimal HTML | N/A |

### Backend

| Platform | Language | Framework | API Design | Auth |
|----------|----------|-----------|------------|------|
| Horns Code Agents | Python 3.12 | FastAPI | REST v1 | X-API-Key |
| Workflow Dashboard | TypeScript | Next.js API Routes | Internal only | Optional |
| AI Agents | Python 3.12 | FastAPI | REST | None |

### Deployment

| Platform | Docker | Compose | Ports | Services |
|----------|--------|---------|-------|----------|
| Horns Code Agents | ✅ | ✅ | 4847, 9476 | 2 (dashboard, agents-api) |
| Workflow Dashboard | ✅ | ✅ | 3004 | 1 (monolith) |
| AI Agents | ✅ | ✅ | 8000 | 1 (agents-api) |

---

## Use Case Recommendations

### Choose **Horns Code Agents** if you need:
- ✅ Comprehensive security testing (18 agents)
- ✅ Both URL and code scanning
- ✅ Smart features (git diff analysis, scheduling)
- ✅ Production-ready REST API
- ✅ Modern UI with React 19 + Next.js 16
- ✅ Static code analysis (Semgrep, Bandit, Ruff)
- ✅ Secret detection (gitleaks, detect-secrets)
- ✅ Infrastructure scanning (Terraform, K8s, Docker)

**Best for**: DevSecOps teams, security audits, compliance checks

---

### Choose **Workflow Dashboard** if you need:
- ✅ Visual workflow building (drag & drop)
- ✅ "Vibe coding" (natural language → workflow)
- ✅ Multi-model routing (cost optimization)
- ✅ Budget enforcement
- ✅ MCP tools integration (75+ tools)
- ✅ Human-in-the-loop permissions
- ✅ Workflow automation

**Best for**: AI workflow prototyping, cost-conscious AI development, building custom AI agents

---

### Choose **AI Agents** if you need:
- ✅ CLI-first approach
- ✅ Lightweight Python-only solution
- ✅ CI/CD pipeline integration (GitHub Actions)
- ✅ Minimal dependencies
- ✅ Simple agent framework
- ✅ Quick security scans

**Best for**: DevOps teams, CI/CD pipelines, command-line automation

---

## Architecture Philosophy

### Horns Code Agents
**Philosophy**: "Comprehensive testing platform with dual-mode scanning"
- Specialized testing agents for every use case
- URL scanning for live apps + Code scanning for repositories
- Production-ready with full API, auth, rate limiting
- Smart automation (git diff, scheduling)

### Workflow Dashboard
**Philosophy**: "Visual workflow orchestration with cost optimization"
- Build AI workflows visually (no code)
- Optimize costs with multi-model routing
- Human oversight for risky operations
- Integration over specialization (MCP tools)

### AI Agents
**Philosophy**: "Lightweight CLI testing framework"
- Command-line first
- Simple core agents
- CI/CD integration
- Minimal dependencies

---

## Integration Potential

### Can they work together?

**Yes!** Here's how:

1. **Horns Code Agents + Workflow Dashboard**:
   - Use Workflow Dashboard's visual builder to orchestrate Horns Code Agents scans
   - Already integrated: `horns_scan` node type in workflow builder
   - Workflow Dashboard can trigger scans via Horns API

2. **Horns Code Agents + AI Agents**:
   - Migrate agents from AI Agents to Horns Code Agents
   - Use AI Agents' CLI for quick scans
   - Use Horns Code Agents for comprehensive testing

3. **Workflow Dashboard + AI Agents**:
   - Use Workflow Dashboard to build workflows that call AI Agents CLI
   - Combine visual building with CLI automation

---

## Evolution Timeline

```
AI Agents (v1)
  ↓
  Original Python framework
  5 core agents
  CLI-first

  ↓

Workflow Dashboard (v2)
  ↓
  Added visual workflow builder
  Multi-model routing
  MCP tools integration
  QA testing with Gemini Vision

  ↓

Horns Code Agents (v3) ← Current
  ↓
  Combined best of both worlds
  18 specialized testing agents
  Dual-mode scanning (URL + Code)
  Smart features (git diff, scheduling)
  Production-ready REST API
  Modern Next.js 16 + React 19
```

---

## Recommendations

### For New Projects
1. **If building AI workflows**: Start with **Workflow Dashboard**
2. **If testing security/compliance**: Start with **Horns Code Agents**
3. **If integrating into CI/CD**: Start with **AI Agents** (CLI) or **Horns Code Agents** (API)

### For Migration
1. **From AI Agents → Horns Code Agents**: Migrate agents, gain UI + smart features
2. **From Workflow Dashboard → Horns Code Agents**: Keep workflow builder, add specialized testing
3. **Use both**: Workflow Dashboard for orchestration + Horns Code Agents for testing

---

## Conclusion

All three platforms serve different needs:

- **Horns Code Agents**: Best-in-class security testing platform (URL + Code)
- **Workflow Dashboard**: Best-in-class visual workflow builder
- **AI Agents**: Best-in-class CLI testing framework

**The ideal setup**: Use all three together!
- Build workflows in **Workflow Dashboard**
- Test with **Horns Code Agents** (18 agents, dual-mode)
- Automate with **AI Agents** (CLI in CI/CD)

---

**Report Generated**: 2026-02-13T21:45:00-06:00
**Platforms Compared**: 3
**Total Features Analyzed**: 40+
