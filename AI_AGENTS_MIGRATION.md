# Migration Guide: AI Agents → Horns Code Agents

**From**: `/home/horns/ai-agents/` (5 agents, CLI-only)
**To**: `/home/horns/horns-code-agents/` (18 agents, Web UI + API)

---

## Why Migrate?

### What You Gain
✅ **13 additional agents** (18 total vs 5)
✅ **Web UI** - No more CLI-only, beautiful dashboard
✅ **Code scanning** - Static analysis with Semgrep, Bandit, Ruff
✅ **Smart features** - Git diff analysis, scheduled scans
✅ **Modern stack** - Next.js 16, React 19, TypeScript
✅ **Better reports** - SARIF format for GitHub Security tab

### What You Keep
✅ All 5 original agents (security, performance, accessibility, api_contract, data_validation)
✅ Same report formats (JSON, HTML, Markdown)
✅ Docker deployment
✅ Playwright browser automation

---

## Quick Comparison

| Feature | AI Agents (Old) | Horns Code Agents (New) |
|---------|-----------------|-------------------------|
| Agents | 5 | 18 |
| UI | None | Full dashboard |
| CLI | ✅ | Coming in Month 1 |
| API | Basic | Full REST API v1 |
| URL Scanning | ✅ | ✅ |
| Code Scanning | ❌ | ✅ |
| Git Diff Analysis | ❌ | ✅ |
| Scheduled Scans | ❌ | ✅ |
| Docker | ✅ | ✅ |

---

## Migration Steps

### Step 1: Install Horns Code Agents

```bash
# Clone repository
git clone https://github.com/yourusername/horns-code-agents
cd horns-code-agents

# Configure environment
cp .env.example .env
# Edit .env with your API keys (optional)

# Start services
docker compose up -d

# Verify
curl http://localhost:9476/api/v1/health
# Should return: {"status": "healthy", "agents_count": 44, ...}
```

### Step 2: Test With Same Scan

**Old (AI Agents)**:
```bash
cd ~/ai-agents
horns-agents scan https://example.com --agents security --format json
```

**New (Horns Code Agents - Web UI)**:
1. Open http://localhost:4847/scans
2. Select "URL Scan"
3. Enter target: `https://example.com`
4. Check "Security Scanner"
5. Select format: JSON
6. Click "Start Scan"

**New (Horns Code Agents - API)**:
```bash
curl -X POST http://localhost:9476/api/v1/scans \
  -H "X-API-Key: test-key-123" \
  -H "Content-Type: application/json" \
  -d '{
    "target_url": "https://example.com",
    "agents": ["security"],
    "report_format": "json"
  }'
```

### Step 3: Update CI/CD Pipelines

**Old GitHub Actions**:
```yaml
# .github/workflows/security-scan.yml
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Run Horns Scan
        run: |
          docker run --rm horns-agents \
            scan https://staging.example.com --agents security
```

**New GitHub Actions**:
```yaml
# .github/workflows/security-scan.yml
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Run Horns Scan
        run: |
          curl -X POST ${{ secrets.HORNS_API_URL }}/api/v1/scans \
            -H "X-API-Key: ${{ secrets.HORNS_API_KEY }}" \
            -H "Content-Type: application/json" \
            -d '{
              "target_url": "https://staging.example.com",
              "agents": ["security"],
              "report_format": "sarif"
            }' \
            -o report.sarif

      - name: Upload to GitHub Security
        uses: github/codeql-action/upload-sarif@v2
        with:
          sarif_file: report.sarif
```

---

## Agent Mapping

All AI Agents agents exist in Horns Code Agents:

| AI Agents Agent | Horns Code Agents Agent | Notes |
|-----------------|-------------------------|-------|
| `security` | `security` | ✅ Same |
| `performance` | `performance` | ✅ Same |
| `accessibility` | `accessibility` | ✅ Same |
| `api_contract` | `api_contract` | ✅ Same |
| `data_validation` | `data_validation` | ✅ Same |

**PLUS 13 new agents**:
- `privacy_scanner` - Cookie security, GDPR compliance
- `compliance_auditor` - SOC2, PCI-DSS, HIPAA
- `dependency_risk` - Vulnerable dependency detection
- `ai_validator` - OWASP LLM Top 10, prompt injection
- `source_code` - Multi-language static analysis (Semgrep, Bandit, Ruff)
- `secret_scanner` - Credential detection (gitleaks, detect-secrets)
- `iac_scanner` - Terraform, Kubernetes, Docker security
- `visual_regression` - Screenshot diffing
- `drift_detector` - Configuration drift detection
- `cost_optimizer` - Caching, compression analysis
- `api_deprecation` - Sunset headers, deprecated endpoints
- `incident_responder` - Health monitoring, SLA validation
- `chaos_engineer` - Resilience testing

---

## CLI Replacement (Coming Month 1)

**Current workaround** (use API):
```bash
# Create bash alias for old CLI
alias horns-agents='horns-api-scan'

# horns-api-scan function
function horns-api-scan() {
  if [ "$1" = "scan" ]; then
    TARGET_URL="$2"
    AGENTS="$4"  # Assumes --agents flag

    curl -X POST http://localhost:9476/api/v1/scans \
      -H "X-API-Key: test-key-123" \
      -H "Content-Type: application/json" \
      -d "{
        \"target_url\": \"$TARGET_URL\",
        \"agents\": [\"$(echo $AGENTS | tr ',' '", "')\"],
        \"report_format\": \"json\"
      }"
  elif [ "$1" = "list" ]; then
    curl http://localhost:9476/api/v1/agents -H "X-API-Key: test-key-123"
  fi
}

# Usage (same as before!)
horns-agents scan https://example.com --agents security
horns-agents list
```

**Coming in Month 1** - Native CLI:
```bash
pip install horns-agents
horns-agents scan https://example.com --agents security
```

---

## Script Migration Examples

### Example 1: Nightly Security Scan

**Old script** (`scan-nightly.sh`):
```bash
#!/bin/bash
cd ~/ai-agents
docker compose run --rm horns-agents \
  scan https://production.example.com \
  --agents security,performance \
  --format html \
  --output ./reports
```

**New script** (`scan-nightly.sh`):
```bash
#!/bin/bash
HORNS_API="http://localhost:9476/api/v1"
API_KEY="your-api-key-here"

# Create scan
SCAN_ID=$(curl -s -X POST "$HORNS_API/scans" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "target_url": "https://production.example.com",
    "agents": ["security", "performance"],
    "report_format": "html"
  }' | jq -r '.scan_id')

echo "Scan created: $SCAN_ID"

# Wait for completion
while true; do
  STATUS=$(curl -s "$HORNS_API/scans/$SCAN_ID" \
    -H "X-API-Key: $API_KEY" | jq -r '.status')

  if [ "$STATUS" = "completed" ]; then
    break
  fi

  echo "Status: $STATUS"
  sleep 5
done

# Download report
curl -s "$HORNS_API/scans/$SCAN_ID/results" \
  -H "X-API-Key: $API_KEY" \
  > ./reports/scan-$(date +%Y%m%d).html

echo "Report saved to ./reports/scan-$(date +%Y%m%d).html"
```

### Example 2: Multi-Site Scan

**Old Python script**:
```python
import subprocess
import json

sites = [
    "https://site1.example.com",
    "https://site2.example.com",
    "https://site3.example.com",
]

for site in sites:
    subprocess.run([
        "docker", "compose", "run", "--rm", "horns-agents",
        "scan", site,
        "--agents", "security,accessibility",
        "--format", "json"
    ])
```

**New Python script**:
```python
import requests
import json
import time

HORNS_API = "http://localhost:9476/api/v1"
API_KEY = "your-api-key-here"

sites = [
    "https://site1.example.com",
    "https://site2.example.com",
    "https://site3.example.com",
]

for site in sites:
    # Create scan
    response = requests.post(
        f"{HORNS_API}/scans",
        headers={"X-API-Key": API_KEY},
        json={
            "target_url": site,
            "agents": ["security", "accessibility"],
            "report_format": "json"
        }
    )

    scan_id = response.json()["scan_id"]
    print(f"Scan created for {site}: {scan_id}")

    # Wait for completion
    while True:
        status_response = requests.get(
            f"{HORNS_API}/scans/{scan_id}",
            headers={"X-API-Key": API_KEY}
        )

        status = status_response.json()["status"]

        if status == "completed":
            break

        print(f"{site}: {status}")
        time.sleep(5)

    # Get results
    results = requests.get(
        f"{HORNS_API}/scans/{scan_id}/results",
        headers={"X-API-Key": API_KEY}
    ).json()

    print(f"{site}: {results['summary']}")
```

---

## New Features You Should Try

### 1. Code Scanning (Static Analysis)

**What you couldn't do before**:
```bash
# AI Agents didn't support code scanning
```

**What you can do now**:
1. Open http://localhost:4847/scans
2. Select "Code Scan" mode
3. Enter repository path: `/path/to/your/code`
4. Select agents:
   - Source Code Analyzer (Semgrep, Bandit, Ruff)
   - Secret Scanner (gitleaks, detect-secrets)
   - IaC Scanner (Terraform, K8s, Docker)
5. Click "Start Scan"

**Finds**:
- Security vulnerabilities in code
- Hardcoded secrets and API keys
- Infrastructure misconfigurations
- Code quality issues

### 2. Smart Test Selection (Git Diff Analysis)

1. Make code changes in your repository
2. Run `git diff main...feature-branch > changes.txt`
3. Open http://localhost:4847/scans
4. Click "Smart Selection" tab
5. Paste git diff output
6. AI recommends relevant agents based on files changed
7. One-click apply recommendations

**Example**:
- Changed `Login.tsx` → Recommends: Security, Accessibility
- Changed `package.json` → Recommends: Dependency Risk
- Changed `terraform/` → Recommends: IaC Scanner

### 3. Scheduled Scans (Continuous Monitoring)

1. Open http://localhost:4847/scans
2. Click "Scheduled Scans" tab
3. Click "New Schedule"
4. Configure:
   - Name: "Production Nightly Scan"
   - URL: https://production.example.com
   - Frequency: Daily at midnight
   - Agents: Security, Performance, Accessibility
   - Email notification: your@email.com
5. Click "Create Schedule"

**Benefits**:
- Automatic recurring scans
- Catch regressions early
- No manual intervention needed

---

## Troubleshooting

### Issue: "Cannot connect to API"

**Solution**:
```bash
# Check if services are running
docker compose ps

# Should see:
# horns-dashboard   Running   0.0.0.0:4847->4847/tcp
# horns-agents-api  Running   0.0.0.0:9476->9476/tcp

# If not, start them
docker compose up -d
```

### Issue: "No agents found"

**Solution**:
```bash
# Check agents-api health
curl http://localhost:9476/api/v1/health

# Should return agents_count: 44
# If 0, rebuild containers
docker compose down
docker compose build
docker compose up -d
```

### Issue: "API key required"

**Solution**:
```bash
# Option 1: Use default test key
X-API-Key: test-key-123

# Option 2: Disable auth
# In .env file:
HORNS_API_KEY=  # Leave empty

# Restart
docker compose restart agents-api
```

---

## Rollback Plan (If Needed)

If you need to rollback to AI Agents:

```bash
# Keep both running (different ports)
cd ~/ai-agents
docker compose up -d  # Runs on port 8000

cd ~/horns-code-agents
docker compose up -d  # Runs on ports 4847, 9476

# They don't conflict!
```

---

## Support

### Getting Help
- **Documentation**: `/home/horns/horns-code-agents/`
- **API Docs**: http://localhost:9476/docs
- **Issues**: GitHub Issues
- **Questions**: Slack #platform-consolidation

### Common Questions

**Q: Will my old reports be compatible?**
A: Yes! JSON and HTML formats are identical. Markdown is compatible.

**Q: Do I need to change my deployment?**
A: Yes, different ports (9476 vs 8000). Update configs.

**Q: Can I keep using the CLI?**
A: Coming in Month 1. Use API wrapper script for now (see above).

**Q: What about Slack notifications?**
A: Coming in Month 1. Use webhook with API for now.

---

## Timeline

### ✅ Now (Week 1)
- Horns Code Agents fully functional
- Web UI available
- API v1 ready
- All agents working

### ⏳ Month 1
- CLI wrapper available
- GitHub Actions template
- Slack integration
- Migration tools

### ⏳ Month 2-3
- Advanced features (multi-model routing, budget enforcement)
- Enhanced CI/CD integration
- Enterprise features

### ⏳ Month 4+
- AI Agents repository archived
- Full consolidation complete

---

**Status**: Ready to Migrate ✅
**Effort**: Low (API-based migration)
**Risk**: Low (all features preserved + enhanced)
**Recommendation**: Migrate now, gain 13 new agents + UI + smart features

🚀 **Start here**: http://localhost:4847
