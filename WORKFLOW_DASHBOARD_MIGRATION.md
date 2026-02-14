# Migration Guide: Workflow Dashboard → Horns Code Agents

**From**: `/home/horns/workflow-dashboard/` (Visual builder, 0 testing agents)
**To**: `/home/horns/horns-code-agents/` (Visual builder + 18 testing agents)

---

## Why Migrate?

### What You Gain
✅ **18 specialized testing agents** - Security, accessibility, performance, compliance
✅ **Dual-mode scanning** - Test URLs AND source code
✅ **Smart features** - Git diff analysis, scheduled scans
✅ **Production-ready API** - REST API v1 with auth, rate limiting
✅ **Better reports** - SARIF, CSV formats for CI/CD integration

### What You Keep
✅ Visual workflow builder (same interface)
✅ Workflow node types (all existing nodes)
✅ Vibe code generator
✅ Next.js App Router architecture
✅ Modern UI (React 19)

### What's Coming
⏳ Multi-model routing (Month 2)
⏳ Budget enforcement (Month 2)
⏳ MCP tools (75+) (Month 3)
⏳ Permission system (Month 3)

---

## Quick Comparison

| Feature | Workflow Dashboard (Old) | Horns Code Agents (New) |
|---------|--------------------------|-------------------------|
| Visual Builder | ✅ | ✅ |
| Testing Agents | 0 | 18 |
| Vibe Coding | ✅ | ✅ |
| QA Test Agent | ✅ | ✅ |
| Multi-Model Routing | ✅ | Coming Month 2 |
| Budget Enforcement | ✅ | Coming Month 2 |
| MCP Tools (75+) | ✅ | Coming Month 3 |
| URL Scanning | ❌ | ✅ |
| Code Scanning | ❌ | ✅ |
| Smart Test Selection | ❌ | ✅ |
| Scheduled Scans | ❌ | ✅ |
| REST API | ❌ | ✅ Full API v1 |

---

## Migration Steps

### Step 1: Install Horns Code Agents

```bash
# Clone repository
git clone https://github.com/yourusername/horns-code-agents
cd horns-code-agents

# Configure environment
cp .env.example .env
# Copy your API keys from Workflow Dashboard .env

# Start services
docker compose up -d

# Verify
open http://localhost:4847
```

### Step 2: Export Workflows (Optional)

**From Workflow Dashboard**:
1. Open http://localhost:3004/builder
2. Click "Export" button
3. Save `workflow.json`

**Import to Horns Code Agents**:
1. Open http://localhost:4847/builder
2. Click "Import" button
3. Select `workflow.json`
4. Workflows are now in Horns Code Agents!

### Step 3: Test Workflow Builder

**Old (Workflow Dashboard)**:
```bash
cd ~/workflow-dashboard
npm run dev
# Open http://localhost:3004/builder
```

**New (Horns Code Agents)**:
```bash
cd ~/horns-code-agents
docker compose up -d
# Open http://localhost:4847/builder
# Same UI, same functionality!
```

### Step 4: Try New Features

#### 4.1 Security Scans
1. Open http://localhost:4847/scans
2. Select "URL Scan"
3. Enter target URL
4. Select agents (Security, Accessibility, Performance)
5. Click "Start Scan"

#### 4.2 Code Scanning
1. Open http://localhost:4847/scans
2. Select "Code Scan"
3. Enter repository path
4. Select code agents (Source Code Analyzer, Secret Scanner, IaC Scanner)
5. Click "Start Scan"

#### 4.3 Smart Test Selection
1. Make code changes
2. Run `git diff main...feature > changes.txt`
3. Open http://localhost:4847/scans
4. Click "Smart Selection" tab
5. Paste git diff
6. AI recommends relevant agents
7. One-click apply

---

## Feature Mapping

### Visual Workflow Builder ✅

**Status**: ✅ Identical in Horns Code Agents

**Node Types**:
- Input, Output - ✅ Same
- AI Agent - ✅ Same
- API Call - ✅ Same
- Transform - ✅ Same
- Conditional - ✅ Same
- Loop - ✅ Same
- **NEW**: Horns Scan - ⭐ Security testing node

**Usage**: No changes needed, works exactly the same!

### Vibe Code Generator ✅

**Status**: ✅ Same in Horns Code Agents

**Usage**:
```
Type natural language: "Create an email workflow"
AI generates nodes automatically
```

**New capability**: Can now generate workflows with `horns_scan` nodes for security testing!

### QA Test Agent ✅

**Status**: ✅ Available in Horns Code Agents

**Location**: http://localhost:4847/qa

**Features**:
- Playwright browser automation
- Gemini Vision AI validation
- Screenshot capture
- Real-time test streaming

### Multi-Model Routing ⏳

**Status**: ⏳ Coming in Month 2

**Temporary workaround**: Use single model (Claude Sonnet or Gemini Flash)

**What's coming**:
```typescript
// Automatic routing based on complexity
Simple tasks → Gemini Flash ($0.10/1M tokens)
Moderate tasks → Claude Sonnet ($3/1M tokens)
Complex reasoning → Claude Opus ($15/1M tokens)
```

### Budget Enforcement ⏳

**Status**: ⏳ Coming in Month 2

**Temporary workaround**: Monitor API usage manually

**What's coming**:
- Daily/weekly/monthly spending limits
- Automatic cutoffs when limit reached
- Usage dashboard
- Cost tracking per workflow

### MCP Tools (75+) ⏳

**Status**: ⏳ Coming in Month 3

**Temporary workaround**: Use API calls for now

**What's coming**:
- File system operations
- Git operations
- Web scraping
- Database access
- All 75+ MCP tools from Workflow Dashboard

---

## New Features in Horns Code Agents

### 1. Specialized Testing Agents (18 Total)

**What you didn't have before**: No testing agents at all

**What you get now**:

#### Security Agents (6)
- **Security Scanner** - Headers, TLS, CSP, HSTS
- **Privacy Scanner** - Cookie security, GDPR compliance
- **Compliance Auditor** - SOC2, PCI-DSS, HIPAA
- **AI Validator** - OWASP LLM Top 10, prompt injection
- **Secret Scanner** - Credential detection
- **Dependency Risk** - Vulnerable dependency detection

#### Accessibility & Performance (3)
- **Accessibility Auditor** - WCAG 2.1 compliance
- **Performance Monitor** - Core Web Vitals
- **Visual Regression** - Screenshot diffing

#### API & Data (3)
- **API Contract Validator** - OpenAPI/Swagger
- **Data Validator** - PII detection, schema validation
- **API Deprecation Detector** - Sunset headers

#### Code Analysis (3)
- **Source Code Analyzer** - Multi-language static analysis
- **IaC Scanner** - Terraform, K8s, Docker security
- **Chaos Engineer** - Resilience testing

#### DevOps (3)
- **Drift Detector** - Configuration drift
- **Cost Optimizer** - Caching, compression analysis
- **Incident Responder** - Health monitoring, SLA

### 2. Dual-Mode Scanning

**URL Scanning** - Test live applications:
```
Target: https://your-app.com
Agents: Security, Accessibility, Performance
Output: HTML report with findings
```

**Code Scanning** - Analyze source code:
```
Target: /path/to/repository
Agents: Source Code, Secret Scanner, IaC Scanner
Output: SARIF report for GitHub Security tab
```

### 3. Smart Test Selection

**Git diff → Agent recommendations**:
```
Changed files:
- src/components/Login.tsx
- src/api/auth.ts
- package.json

AI recommends:
✅ Security Scanner (HIGH) - Auth code changed
✅ Accessibility (HIGH) - React component changed
✅ Dependency Risk (MEDIUM) - Dependencies updated
```

### 4. Scheduled Scans

**Continuous monitoring**:
```
Schedule: Daily at midnight
Target: https://production.example.com
Agents: Security, Performance, Compliance
Notify: security@company.com
```

### 5. Production-Ready REST API

**API v1 endpoints**:
```
GET  /api/v1/health
GET  /api/v1/agents
POST /api/v1/scans
GET  /api/v1/scans/{scan_id}
GET  /api/v1/scans/{scan_id}/results
```

**Integration example**:
```bash
curl -X POST http://localhost:9476/api/v1/scans \
  -H "X-API-Key: your-key" \
  -d '{"target_url": "https://example.com", "agents": ["security"]}'
```

---

## Workflow Integration

### Using Horns Scan Node in Workflows

**In Workflow Builder**:
1. Drag "Horns Scan" node from palette
2. Configure:
   - Target URL or Code Path
   - Select testing agents
   - Choose output format
3. Connect to other nodes
4. Run workflow

**Example Workflow**:
```
Start
  → API Call (deploy to staging)
  → Horns Scan (security test staging)
  → Conditional (if passed)
      → API Call (deploy to production)
      → Horns Scan (verify production)
      → Slack notification (success)
```

---

## Port Changes

### Workflow Dashboard Ports
- **Development**: http://localhost:3004

### Horns Code Agents Ports
- **Dashboard (Production)**: http://localhost:4847
- **Dashboard (Development)**: http://localhost:4848
- **Agents API**: http://localhost:9476

**Note**: Both can run simultaneously (different ports)!

---

## Environment Variables

### Copy Your API Keys

**From** `/home/horns/workflow-dashboard/.env.local`:
```env
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=AIza...
OPENAI_API_KEY=sk-...
```

**To** `/home/horns/horns-code-agents/.env`:
```env
# Copy all your API keys
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=AIza...
OPENAI_API_KEY=sk-...

# New keys for Horns Code Agents
HORNS_API_KEY=your-api-key-here
DASHBOARD_API_KEY=your-dashboard-api-key-here
```

---

## Data Migration

### Export Workflows

```bash
# From Workflow Dashboard
cd ~/workflow-dashboard

# Export all workflows
cp -r ~/.claude/workflows ~/workflow-backups/

# Import to Horns Code Agents
mkdir -p ~/.claude/projects/horns-code-agents/workflows
cp -r ~/workflow-backups/* ~/.claude/projects/horns-code-agents/workflows/
```

### Migrate Settings

**Settings to copy**:
- API keys (Claude, Gemini, OpenAI)
- Model preferences
- Budget limits (coming Month 2)
- Notification settings

**Copy from**: Workflow Dashboard Settings UI
**To**: Horns Code Agents Settings UI (http://localhost:4847/settings)

---

## Testing Your Migration

### Checklist

- [ ] Horns Code Agents running (http://localhost:4847)
- [ ] Workflows imported successfully
- [ ] API keys configured
- [ ] Visual builder works (http://localhost:4847/builder)
- [ ] Vibe code generator works
- [ ] QA test agent accessible (http://localhost:4847/qa)
- [ ] Security scans work (http://localhost:4847/scans)
- [ ] Workflows execute successfully

### Test Workflow

1. Create simple workflow:
   ```
   Start → AI Agent (summarize text) → Output
   ```
2. Run workflow
3. Verify output

### Test Security Scan

1. Open http://localhost:4847/scans
2. Scan `https://example.com`
3. Select "Security Scanner"
4. Verify report generated

---

## What's Different?

### UI Changes

**Workflow Dashboard**:
- Single-page app on http://localhost:3004
- Builder at http://localhost:3004/builder

**Horns Code Agents**:
- Multi-page app on http://localhost:4847
- Builder at http://localhost:4847/builder
- **NEW**: Scans at http://localhost:4847/scans
- **NEW**: Navigation sidebar with more sections

### New Navigation

```
Dashboard (/)
├─ Settings
├─ Memory
├─ Agents
├─ MCP Tools
├─ Visual Builder ← Same as Workflow Dashboard
├─ QA Tests
└─ Security Scans ← NEW!
```

---

## Troubleshooting

### Issue: "Workflows not loading"

**Solution**:
```bash
# Check workflow directory
ls ~/.claude/workflows

# If empty, import from Workflow Dashboard
cp -r ~/workflow-dashboard-backups/*.json ~/.claude/workflows/

# Restart dashboard
docker compose restart dashboard
```

### Issue: "API keys not working"

**Solution**:
```bash
# Verify .env file
cat .env | grep API_KEY

# Restart services
docker compose down
docker compose up -d
```

### Issue: "Port already in use"

**Solution**:
```bash
# Stop Workflow Dashboard first
cd ~/workflow-dashboard
npm run dev  # Press Ctrl+C to stop

# Or change ports in docker-compose.yml
services:
  dashboard:
    ports:
      - "4847:4847"  # Change if needed
```

---

## Rollback Plan

### Keep Both Running (Recommended During Migration)

```bash
# Workflow Dashboard (port 3004)
cd ~/workflow-dashboard
npm run dev

# Horns Code Agents (ports 4847, 9476)
cd ~/horns-code-agents
docker compose up -d

# Test both, migrate gradually
```

### Full Rollback

```bash
# Stop Horns Code Agents
cd ~/horns-code-agents
docker compose down

# Use Workflow Dashboard
cd ~/workflow-dashboard
npm run dev
```

---

## Timeline

### ✅ Now (Week 1)
- Visual workflow builder: ✅ Same
- Vibe coding: ✅ Same
- QA testing: ✅ Same
- **NEW**: 18 testing agents
- **NEW**: Security scans
- **NEW**: Code scanning
- **NEW**: Smart test selection
- **NEW**: Scheduled scans

### ⏳ Month 2
- Multi-model routing: ⏳ Coming
- Budget enforcement: ⏳ Coming
- Enhanced workflows

### ⏳ Month 3
- MCP tools (75+): ⏳ Coming
- Permission system: ⏳ Coming
- Enterprise features

### ⏳ Month 4+
- Workflow Dashboard archived
- Full consolidation complete

---

## Feature Request

**Missing a feature from Workflow Dashboard?**

Please let us know:
- GitHub Issues: Report missing features
- Priority: We'll add based on user feedback
- Timeline: Most features coming Month 2-3

**Already planned**:
- ✅ Multi-model routing (Month 2)
- ✅ Budget enforcement (Month 2)
- ✅ MCP tools integration (Month 3)
- ✅ Permission system (Month 3)

---

## Support

### Getting Help
- **Documentation**: `/home/horns/horns-code-agents/`
- **Web UI**: http://localhost:4847
- **API Docs**: http://localhost:9476/docs
- **Issues**: GitHub Issues
- **Questions**: Slack #platform-consolidation

### Common Questions

**Q: Will my workflows still work?**
A: Yes! Same workflow engine, same builder, same nodes.

**Q: What about my saved workflows?**
A: Copy from `~/.claude/workflows` to new location (see Data Migration above).

**Q: Can I keep using Workflow Dashboard?**
A: Yes, during migration. Both can run simultaneously on different ports.

**Q: When will multi-model routing be available?**
A: Month 2 (coming soon). It's our highest priority missing feature.

**Q: What about MCP tools?**
A: Month 3. We're adding all 75+ tools from Workflow Dashboard.

---

**Status**: Ready to Migrate ✅
**Effort**: Low (same UI, just move data)
**Risk**: Low (all core features preserved)
**Recommendation**: Migrate now, gain 18 testing agents + API + smart features

🚀 **Start here**: http://localhost:4847

**Benefits**: Keep everything you love + 18 new testing agents + dual-mode scanning!
