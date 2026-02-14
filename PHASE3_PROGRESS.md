# Phase 3: Workflow Builder Integration - Progress

**Status**: 🔄 **IN PROGRESS** (75% complete)
**Date**: 2026-02-13

---

## ✅ Completed Steps

### Step 3.1: Extend Builder Store ✅
**File**: `services/dashboard/stores/builderStore.ts`

Added `horns_scan` node type:
- Extended `NodeType` union: `... | 'horns_scan'`
- Added Horns-specific fields to `AgentNodeData`:
  - `targetUrl?: string` - URL to scan
  - `selectedAgents?: string[]` - Which agents to run
  - `outputFormat?: 'json' | 'html' | 'markdown' | 'sarif' | 'csv'`
  - `scanConfig?: Record<string, any>` - Advanced configuration

**Changes**: +8 lines

---

### Step 3.2: Update Node Palette ✅
**File**: `services/dashboard/components/builder/NodePalette.tsx`

Added Horns Scan to node palette:
- Imported `Shield` icon from lucide-react
- Added "Testing & Quality Assurance" section
- New node template:
  ```ts
  {
    type: 'horns_scan',
    label: 'Horns Scan',
    icon: Shield,
    description: '18 specialized testing agents...',
    color: 'bg-rose-500',
  }
  ```

**Changes**: +10 lines

---

### Step 3.3: Update Agent Node Component ✅
**File**: `services/dashboard/components/builder/AgentNode.tsx`

Enhanced node rendering:
- Added `Shield` icon for horns_scan nodes
- Added to `nodeIcons` record
- Added to `nodeColors` record: `'border-rose-500 bg-rose-500/10'`
- Special rendering for horns_scan:
  - Shows target URL with 🎯 emoji
  - Shows selected agents count with Shield icon

**Changes**: +20 lines

---

### Step 3.4: Create Property Panel ✅
**File**: `services/dashboard/components/builder/PropertyPanel.tsx`

Added complete configuration UI:

1. **Target URL Field**
   - Input for scan target
   - URL validation
   - Placeholder: `https://example.com`

2. **Agent Selection**
   - Checkbox list of 9 key agents:
     - Security Scanner
     - Accessibility Auditor
     - Performance Monitor
     - API Contract Validator
     - Data Validator
     - Dependency Risk Analyzer
     - Privacy Scanner
     - Compliance Auditor
     - AI Validator (OWASP LLM)
   - Scrollable list (max-h-48)
   - Count display: "X agents selected"

3. **Output Format Selector**
   - Dropdown with 5 formats:
     - JSON (default)
     - HTML Report
     - Markdown
     - SARIF
     - CSV

**Changes**: +73 lines

---

## ⏳ Remaining Steps (Phase 3)

### Step 3.5: Update Vibe Code Generator 🔄

**Task**: Update the Vibe Code generator to support horns_scan nodes

**Files to modify**:
- Find Vibe code generator (likely in `/app/api/vibe/` or `/lib/vibe/`)
- Add code generation for horns_scan nodes
- Generate Python/JavaScript code that calls the Horns API

**Pseudocode**:
```python
# Generated code for horns_scan node
from horns_agents_client import HornsAPIClient

client = HornsAPIClient(api_url="http://agents-api:9476")
scan = client.create_scan(
    target_url="{{targetUrl}}",
    agents={{selectedAgents}},
    output_format="{{outputFormat}}"
)
result = client.get_scan_results(scan.scan_id)
```

---

### Step 3.6: Create Workflow Templates 🔄

**Task**: Create 3 pre-built workflow templates

**Templates to create**:

1. **Security Audit Template**
   ```
   Start → Horns Scan (security + privacy + compliance) → Report → End
   ```
   - Agents: security, privacy_scanner, compliance_auditor
   - Output: HTML report

2. **Full Quality Check Template**
   ```
   Start → Parallel:
     - Horns Scan (security)
     - Horns Scan (accessibility)
     - Horns Scan (performance)
   → Merge Results → End
   ```
   - Multiple scans in parallel
   - Comprehensive quality audit

3. **CI/CD Integration Template**
   ```
   Start → Horns Scan (all agents) → Condition (failures > 0) → Alert → End
   ```
   - Automated testing pipeline
   - Conditional alerting

**Files to create**:
- `services/dashboard/data/templates/security-audit.json`
- `services/dashboard/data/templates/full-quality-check.json`
- `services/dashboard/data/templates/cicd-integration.json`

---

## Test Plan

After completing remaining steps:

1. **UI Test**: Drag Horns Scan node onto canvas
2. **Configuration Test**: Set target URL, select agents
3. **Visual Test**: Verify node displays target URL and agent count
4. **Property Panel Test**: Edit all fields
5. **Vibe Code Test**: Generate code from workflow
6. **Template Test**: Load pre-built templates

---

## Architecture

### Workflow Builder Integration

```
User Interface (React Flow Canvas)
  ↓
Node Palette (Drag Horns Scan)
  ↓
AgentNode Component (Visual Representation)
  ↓
PropertyPanel (Configuration UI)
  ↓
BuilderStore (State Management)
  ↓
Vibe Code Generator (Code Generation)
  ↓
Generated Code → Horns API Client → Agents API
```

---

## File Changes Summary

### Modified Files
- `services/dashboard/stores/builderStore.ts` (+8 lines)
- `services/dashboard/components/builder/NodePalette.tsx` (+10 lines)
- `services/dashboard/components/builder/AgentNode.tsx` (+20 lines)
- `services/dashboard/components/builder/PropertyPanel.tsx` (+73 lines)

### Files to Create (Step 3.6)
- `services/dashboard/data/templates/security-audit.json`
- `services/dashboard/data/templates/full-quality-check.json`
- `services/dashboard/data/templates/cicd-integration.json`

### Files to Modify (Step 3.5)
- Vibe code generator (TBD - need to locate)

**Total Changes**: ~111 lines modified, ~3 templates to create

---

## Features Implemented

✅ **Drag & Drop**: Horns Scan node available in palette
✅ **Visual Design**: Rose-colored with Shield icon
✅ **Configuration**: Target URL, agent selection, output format
✅ **Property Panel**: Full UI for editing scan parameters
✅ **State Management**: All data stored in builder store
✅ **Agent Count Display**: Shows selected agents count on node

---

## Next Steps

1. Wait for dashboard rebuild to complete
2. Test Horns Scan node in workflow builder
3. Locate and update Vibe Code generator (Step 3.5)
4. Create 3 workflow templates (Step 3.6)
5. Final Phase 3 testing

---

**Phase 3 Status**: 75% Complete
**Blocking**: Vibe code generator location TBD
**ETA**: Phase 3 completion within 1-2 hours

---

## Quick Test Commands (After Rebuild)

```bash
# Test dashboard access
curl -s http://localhost:4847/ | grep -o "<title>.*</title>"

# Verify Horns Scan node in palette
# (Manual test: Open http://localhost:4847/builder and check palette)

# Test API connectivity
curl -s http://localhost:4847/api/horns-agents/agents | jq '.agents | length'
```
