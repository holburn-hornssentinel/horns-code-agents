# Horns Code Agents - Project Conventions

## Project Overview

Horns Code Agents is a unified AI testing and workflow platform that integrates:
1. **Horns Agent Framework** - 18 specialized Python testing agents with Playwright, Gemini AI
2. **Workflow Dashboard** - Next.js visual workflow builder with AI routing, MCP tools

## Architecture

### Microservice Design
- **services/agents-api** - FastAPI backend (port 9476)
- **services/dashboard** - Next.js frontend (ports 4847 prod, 4848 dev)
- **Docker Compose** orchestration with shared network

### Integration Pattern
- Dashboard is primary UI
- Horns agents exposed as workflow nodes (`horns_scan` type)
- REST API + SSE streaming between services
- Server-side API key authentication (never in browser)

## Code Style

### Python (agents-api)
- Type annotations on all functions
- Async/await for I/O operations
- Pydantic models for data validation
- Three-phase agent lifecycle: discover() → run_universal_tests() → run_feature_tests()
- pytest + respx for testing
- ruff for linting, mypy for type checking

### TypeScript (dashboard)
- Strict mode enabled
- React 19 + Next.js 16 App Router
- Zustand for state management
- Zod for runtime validation
- No `any` types - use `unknown` or proper types

## Testing

### Backend (Python)
- All agents must have tests in `tests/test_agents/`
- Mock external dependencies (NVD, OSV, Gemini)
- Use AsyncMock for browser/AI
- pytest-asyncio for async tests

### Frontend (TypeScript)
- Type check before commits: `npm run type-check`
- E2E tests with Playwright
- Test workflow execution end-to-end

## Commit Messages

Follow Conventional Commits:
- `feat:` - New features
- `fix:` - Bug fixes
- `refactor:` - Code restructuring
- `test:` - Test additions/updates
- `chore:` - Dependencies, config
- `docs:` - Documentation

Example: `feat: add horns_scan node type to workflow builder`

## Environment Variables

All config via environment variables:
- `HORNS_*` prefix for agent framework
- Docker Compose loads `.env` file
- Never commit `.env` (use `.env.example`)

## Ports

**Non-standard ports to avoid conflicts:**
- 9476 - agents-api (FastAPI)
- 4847 - dashboard production (Next.js)
- 4848 - dashboard development (Next.js hot reload)

## Docker

### Development
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

### Production
```bash
docker compose up -d
```

### Testing
```bash
docker compose run --rm agents-api pytest
docker compose run --rm dashboard npm run type-check
```

## Key Patterns

### Agent Lifecycle (BaseAgent)
1. `discover()` - Platform detection, feature discovery
2. `run_universal_tests()` - Tests that always run
3. `run_feature_tests()` - Conditional tests based on discovery

### Structural Validation
Use `passed = sum(checks) >= threshold` for multi-check validation.

### Browser Sharing
- One `BrowserManager` shared across browser agents
- Each agent gets own `Page` via `browser_manager.new_page()`
- Always cleanup in finally blocks

### AI Integration
- AI enrichment is optional (Gemini 2.5 Flash)
- AI never gates pass/fail decisions
- Used for severity analysis and recommendations

## File Organization

### Backend Structure
```
services/agents-api/
├── horns_agents/
│   ├── agents/          # 18 agent directories
│   ├── core/            # BaseAgent, scheduler, browser, etc.
│   ├── web/             # FastAPI app, API v1 router
│   └── integrations/    # Jira, Slack, GitHub
├── tests/
└── pyproject.toml
```

### Frontend Structure
```
services/dashboard/
├── app/                 # Next.js App Router pages + API routes
├── components/          # React components
├── stores/              # Zustand state stores
├── lib/                 # Utilities, hooks, integrations
├── types/               # TypeScript type definitions
└── data/                # Templates, LanceDB
```

## API Contract

### Authentication
All API calls require `X-API-Key` header. Next.js proxy adds this server-side.

### Versioning
FastAPI endpoints under `/api/v1/` for versioning.

### SSE Streaming
Used for real-time scan progress updates. Events: `agent_started`, `agent_completed`, `progress`, `scan_completed`

## Security

- API keys via environment variables
- Server-side auth (never expose keys to browser)
- CSP headers configured in next.config.mjs
- Input validation via Zod (frontend) and Pydantic (backend)
- Design-time security scanning (10 CWE checks in workflow builder)

## Dependencies

### Always Use Latest Stable
- No deprecated packages allowed
- Fix CRITICAL/HIGH vulnerabilities immediately
- Run `npm audit` and `pip check` before commits
- All dependencies pinned in lock files

## Reference Files

- Implementation plan: `/home/horns/horns-code-agents/PLAN.md`
- Original QA agent pattern: `/home/horns/workflow-dashboard/tests/qa_agent.py`
