# Phase 2: API Contract & Integration Layer - Progress

**Status**: 🔄 **IN PROGRESS** (50% complete)

## ✅ Completed Steps

### Step 2.1: API v1 Schemas ✅
**File**: `services/agents-api/horns_agents/web/schemas.py`

Created Pydantic response models for all v1 endpoints:
- ✅ `HealthResponse` - Service health check
- ✅ `AgentInfo`, `AgentListResponse` - Agent catalog
- ✅ `ScanCreateRequest`, `ScanCreateResponse` - Scan initiation
- ✅ `ScanStatusResponse`, `ScanListResponse` - Scan monitoring
- ✅ `ReportResponse` - Full scan reports
- ✅ `RemediationInfo`, `TestResultItem`, `AgentReport` - Test details
- ✅ `ErrorResponse` - Error handling

### Step 2.2: Middleware ✅
**File**: `services/agents-api/horns_agents/web/middleware.py`

Implemented security middleware:
- ✅ API key authentication via `X-API-Key` header
- ✅ Timing-safe key comparison
- ✅ Dev-bypass mode for development
- ✅ Rate limiting (10 requests per 60 seconds)
- ✅ Per-client IP tracking

### Step 2.3: API v1 Router ✅
**File**: `services/agents-api/horns_agents/web/api_v1.py`

Implemented all v1 endpoints:
- ✅ `GET /api/v1/health` - Health check (no auth)
- ✅ `GET /api/v1/agents` - List 18 agents with full metadata
- ✅ `POST /api/v1/scans` - Create scan (placeholder)
- ✅ `GET /api/v1/scans` - List scans with pagination
- ✅ `GET /api/v1/scans/{id}` - Scan status
- ✅ `GET /api/v1/scans/{id}/stream` - SSE progress stream
- ✅ `DELETE /api/v1/scans/{id}` - Cancel scan
- ✅ `GET /api/v1/reports/{id}` - Full report

### Step 2.4: App.py Integration ✅
**File**: `services/agents-api/horns_agents/web/app.py`

Updates:
- ✅ Imported api_v1 router and middleware
- ✅ Added rate limiting middleware
- ✅ Mounted v1 router at `/api/v1`
- ✅ Added root `/health` endpoint

### Health Check Restored ✅
**File**: `docker-compose.yml`

- ✅ Enabled health check using `/api/v1/health`
- ✅ Dashboard dependency now waits for healthy status

## Testing Results

### ✅ Health Endpoints Working
```bash
$ curl http://localhost:9476/health
{
  "status": "healthy",
  "version": "0.2.0",
  "agents_count": 44,
  "browser_available": true,
  "ai_configured": false
}

$ curl http://localhost:9476/api/v1/health
# Same response
```

### ✅ Agents List Working
```bash
$ curl http://localhost:9476/api/v1/agents
# Returns 18 agents with full metadata:
# - name, display_name, description
# - tier, type
# - requires_browser, requires_filesystem
# - checks array
```

### ✅ Agent Metadata Example
```json
{
  "name": "security",
  "display_name": "Security Scanner",
  "description": "Security headers, TLS, CSP, HSTS, vulnerability detection",
  "tier": 1,
  "type": "browser",
  "requires_browser": true,
  "requires_filesystem": false,
  "checks": [
    "HTTPS Enforcement",
    "Security Headers",
    "CSP",
    "HSTS",
    "Cookie Security"
  ]
}
```

## ⏳ Remaining Steps

### Step 2.5: Next.js Integration Client (TODO)
**Location**: `services/dashboard/lib/horns/`

Need to create:
- [ ] `client.ts` - Typed HTTP client for agents-api
- [ ] `sse-client.ts` - SSE stream consumer
- [ ] `agent-metadata.ts` - Agent catalog with icons
- [ ] TypeScript types at `services/dashboard/types/horns.ts`

### Step 2.6: Next.js Proxy Routes (TODO)
**Location**: `services/dashboard/app/api/horns/`

Need to create:
- [ ] `scan/route.ts` - POST (trigger) + GET (list)
- [ ] `scan/[scanId]/route.ts` - GET status
- [ ] `scan/[scanId]/stream/route.ts` - SSE proxy
- [ ] `agents/route.ts` - Agent catalog proxy
- [ ] `health/route.ts` - Health check proxy

### Step 2.7: Update next.config.mjs (TODO)
- [ ] Add `http://agents-api:9476` to CSP `connect-src`
- [ ] Add `http://localhost:9476` to CSP `connect-src`
- [ ] Add `HORNS_API_URL` environment variable

## API Contract Summary

### Base URL
- Docker internal: `http://agents-api:9476`
- External: `http://localhost:9476`

### Authentication
- Header: `X-API-Key: <your-key>`
- Configured via `HORNS_API_KEY` environment variable
- Dev bypass: Set `AUTH_MODE=dev-bypass`

### Endpoints Implemented
| Method | Path | Auth | Status |
|--------|------|------|--------|
| GET | `/health` | No | ✅ Working |
| GET | `/api/v1/health` | No | ✅ Working |
| GET | `/api/v1/agents` | Yes | ✅ Working |
| POST | `/api/v1/scans` | Yes | ⚠️ Placeholder |
| GET | `/api/v1/scans` | Yes | ⚠️ Uses existing data |
| GET | `/api/v1/scans/{id}` | Yes | ⚠️ Uses existing data |
| GET | `/api/v1/scans/{id}/stream` | Yes | ⚠️ Uses existing data |
| DELETE | `/api/v1/scans/{id}` | Yes | ⚠️ Basic implementation |
| GET | `/api/v1/reports/{id}` | Yes | ⚠️ Uses existing data |

**Note**: Scan endpoints currently use the existing `active_scans` and `load_scan_history()` from the old app.py. Full integration with scheduler will come in later phases.

## Next Actions

1. Create Next.js integration library
2. Build proxy API routes
3. Update CSP configuration
4. Test end-to-end flow from dashboard to agents-api

**Estimated Time Remaining**: 2-3 hours
