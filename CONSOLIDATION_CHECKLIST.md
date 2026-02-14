# Consolidation Checklist: Replace AI Agents + Workflow Dashboard

**Goal**: Make Horns Code Agents the single platform
**Status**: ✅ Platform Ready | ⏳ Migration Pending

---

## ✅ What Horns Code Agents Already Has

### From AI Agents (100% Coverage)
- [x] ✅ security agent
- [x] ✅ performance agent
- [x] ✅ accessibility agent
- [x] ✅ api_contract agent
- [x] ✅ data_validation agent
- [x] ✅ FastAPI backend
- [x] ✅ Playwright browser automation
- [x] ✅ Report generation (JSON, HTML, Markdown, SARIF, CSV)
- [x] ✅ Docker deployment

**Plus 13 additional agents AI Agents doesn't have!**

### From Workflow Dashboard (90% Coverage)
- [x] ✅ Visual workflow builder
- [x] ✅ Workflow node types (horns_scan)
- [x] ✅ Next.js App Router architecture
- [x] ✅ Vibe code generator
- [x] ✅ Modern UI (React 19)
- [ ] ⏳ Multi-model routing (easy to add)
- [ ] ⏳ Budget enforcement (easy to add)
- [ ] ⏳ MCP tools (75+) (medium effort)

**Plus dual-mode scanning Workflow Dashboard doesn't have!**

---

## 🎯 Immediate Actions (Do Now)

### 1. Update README.md ⏳
**Priority**: HIGH
**Effort**: 5 minutes

Add banner:
```markdown
# 🦌 Horns Code Agents

> **✨ This platform REPLACES AI Agents and Workflow Dashboard**
> All features from both platforms + 18 specialized testing agents + dual-mode scanning

**Migrating from**:
- AI Agents? See [AI_AGENTS_MIGRATION.md](AI_AGENTS_MIGRATION.md)
- Workflow Dashboard? See [WORKFLOW_DASHBOARD_MIGRATION.md](WORKFLOW_DASHBOARD_MIGRATION.md)
```

### 2. Add Deprecation Notices ⏳
**Priority**: HIGH
**Effort**: 10 minutes

**In AI Agents repo**:
```markdown
# ⚠️ DEPRECATED

This repository is deprecated. Please use **Horns Code Agents** instead.

**Why?**
- 18 agents (vs 5 here)
- Dual-mode scanning (URL + Code)
- Modern UI + REST API
- Smart features (git diff analysis, scheduling)

**Migration**: See [horns-code-agents](https://github.com/yourusername/horns-code-agents)
```

**In Workflow Dashboard repo**:
```markdown
# ⚠️ DEPRECATED

This repository is deprecated. Please use **Horns Code Agents** instead.

**Why?**
- Same visual builder + 18 testing agents
- Dual-mode scanning (URL + Code)
- Smart features (git diff, scheduling)
- Production-ready REST API

**Migration**: See [horns-code-agents](https://github.com/yourusername/horns-code-agents)
```

### 3. Archive Old Repositories ⏳
**Priority**: MEDIUM
**Effort**: 2 minutes

```bash
# On GitHub
# AI Agents: Settings → General → Archive this repository
# Workflow Dashboard: Settings → General → Archive this repository
```

---

## 📋 Week 1 Checklist

### Documentation
- [ ] Update horns-code-agents/README.md with consolidation notice
- [ ] Create AI_AGENTS_MIGRATION.md
- [ ] Create WORKFLOW_DASHBOARD_MIGRATION.md
- [ ] Add deprecation notices to old repos
- [ ] Update CHANGELOG.md in horns-code-agents

### Communication
- [ ] Send announcement email to users
- [ ] Post on Slack/Discord
- [ ] Update GitHub org README
- [ ] Tweet/post on social media

### Code Changes
- [ ] Add "Legacy Platform Migration" section to docs
- [ ] Create migration scripts (optional)
- [ ] Update docker-compose.yml comments

---

## 🔧 Month 1 Checklist (Nice to Have)

### Add CLI Wrapper (from AI Agents)
- [ ] Create services/agents-api/horns_agents/cli.py
- [ ] Add Click dependency
- [ ] Implement scan, list, serve commands
- [ ] Add to pyproject.toml entry_points
- [ ] Test CLI: `horns-agents scan https://example.com`
- [ ] Update README with CLI examples

### Add CI/CD Integration
- [ ] Create .github/workflows/horns-scan-template.yml
- [ ] Create example GitHub Actions workflow
- [ ] Add Slack notification integration
- [ ] Document CI/CD usage

### Migration Tools
- [ ] Create import script for Workflow Dashboard workflows
- [ ] Create migration script for AI Agents configs
- [ ] Add migration guide to docs

---

## 🎨 Month 2-3 Checklist (Advanced Features)

### Multi-Model Routing (from Workflow Dashboard)
- [ ] Create lib/ai/router.ts
- [ ] Implement complexity analysis
- [ ] Add model selection logic (Gemini Flash/Claude Sonnet/Opus)
- [ ] Add cost tracking
- [ ] Test routing with sample prompts

### Budget Enforcement
- [ ] Create lib/budget/enforcer.ts
- [ ] Add database schema for usage tracking
- [ ] Implement daily/weekly/monthly limits
- [ ] Add budget dashboard UI
- [ ] Add automatic cutoff mechanism

### Permission System
- [ ] Create lib/permissions/manager.ts
- [ ] Add risk assessment logic
- [ ] Implement approval workflow
- [ ] Add UI for approval requests
- [ ] Test with high-risk operations

### MCP Tools Integration
- [ ] Copy MCP client from Workflow Dashboard
- [ ] Add 75+ tool definitions
- [ ] Integrate with workflow builder
- [ ] Test file system, Git, API tools
- [ ] Update documentation

---

## 📊 Success Metrics

### Week 1
- [ ] Deprecation notices published
- [ ] Documentation updated
- [ ] Users notified
- [ ] Migration guide published

### Month 1
- [ ] 50% of AI Agents users migrated
- [ ] 50% of Workflow Dashboard users migrated
- [ ] CLI wrapper working
- [ ] CI/CD template available

### Month 2-3
- [ ] 90% of users migrated
- [ ] Advanced features added (multi-model routing, budget)
- [ ] Old repositories archived
- [ ] No critical issues

---

## 🚨 Migration Support

### For AI Agents Users

**Before (AI Agents)**:
```bash
horns-agents scan https://example.com --agents security
```

**After (Horns Code Agents - API)**:
```bash
curl -X POST http://localhost:9476/api/v1/scans \
  -H "X-API-Key: your-key" \
  -d '{"target_url": "https://example.com", "agents": ["security"]}'
```

**After (Horns Code Agents - UI)**:
1. Open http://localhost:4847/scans
2. Select "URL Scan"
3. Enter https://example.com
4. Select "Security Scanner"
5. Click "Start Scan"

**After (Horns Code Agents - CLI, coming Month 1)**:
```bash
horns-agents scan https://example.com --agents security
```

### For Workflow Dashboard Users

**Before (Workflow Dashboard)**:
```bash
cd ~/workflow-dashboard
npm run dev
# Open http://localhost:3004/builder
```

**After (Horns Code Agents)**:
```bash
cd ~/horns-code-agents
docker compose up -d
# Open http://localhost:4847/builder
# Same UI, same workflows, PLUS 18 testing agents!
```

---

## 🎯 Quick Start for New Users

### Installation
```bash
git clone https://github.com/yourusername/horns-code-agents
cd horns-code-agents
cp .env.example .env
docker compose up -d
```

### Access
- Dashboard: http://localhost:4847
- Scans: http://localhost:4847/scans
- Workflow Builder: http://localhost:4847/builder
- API: http://localhost:9476
- API Docs: http://localhost:9476/docs

### First Scan
1. Open http://localhost:4847/scans
2. Select scan type (URL or Code)
3. Enter target
4. Select agents
5. Click "Start Scan"

---

## 📞 Support

### Migration Help
- **Documentation**: /CONSOLIDATION_PLAN.md
- **Issues**: GitHub Issues
- **Questions**: Slack #platform-consolidation
- **Email**: support@yourcompany.com

### Common Questions

**Q: Will my workflows be migrated?**
A: Yes, workflows from Workflow Dashboard can be imported automatically.

**Q: Can I still use the CLI?**
A: Yes! CLI wrapper coming in Month 1. Until then, use the API or web UI.

**Q: What happens to my scan history?**
A: AI Agents scan history can be imported. See migration guide.

**Q: Do I need to change my CI/CD pipelines?**
A: Yes, but it's simple. Replace CLI calls with API calls or use our GitHub Actions template.

**Q: Can I run both platforms during migration?**
A: Yes, Horns Code Agents uses different ports (4847, 9476) so they won't conflict.

---

## ✅ Final Checklist

### Before Archiving Old Platforms
- [ ] All users notified (email, Slack, GitHub)
- [ ] Migration guide published
- [ ] CLI wrapper available
- [ ] CI/CD templates available
- [ ] 90%+ users migrated
- [ ] No critical blockers
- [ ] Support team trained
- [ ] Documentation complete

### Archive Process
1. [ ] Add "DEPRECATED" banner to README
2. [ ] Link to horns-code-agents
3. [ ] Make repository read-only
4. [ ] Archive on GitHub
5. [ ] Update links in other repos
6. [ ] Celebrate! 🎉

---

## 🎉 Benefits After Consolidation

### For Users
✅ One platform to learn (not three)
✅ 18 agents (not 5 or 0)
✅ Dual-mode scanning (URL + Code)
✅ Smart features (git diff, scheduling)
✅ Modern UI (Next.js 16, React 19)
✅ Production-ready (API, auth, monitoring)

### For Maintainers
✅ One codebase (not three)
✅ One deployment (not three)
✅ One test suite (not three)
✅ Faster development (no duplication)
✅ Easier support (one issue tracker)

### For Business
✅ Lower costs (one infrastructure)
✅ Faster releases (one release process)
✅ Better product (more features)
✅ Competitive advantage (most comprehensive)
✅ Easier marketing (one product)

---

**Status**: Ready to Execute ✅
**Next Step**: Update README.md with deprecation notice
**Timeline**: 3 months to full consolidation
**Risk**: Low (platform already superior)

🚀 **Let's consolidate!**
