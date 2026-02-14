/**
 * Scan Form Component
 * Form for creating new scans
 */

'use client';

import { useState } from 'react';
import { Shield, Loader2, Globe, Code } from 'lucide-react';
import { useHornsScan } from '@/lib/hooks/useHornsScan';
import type { ScanRequest } from '@/lib/agents-api/types';

interface ScanFormProps {
  onScanCreated?: (scanId: string) => void;
}

type ScanMode = 'url' | 'code';

const URL_AGENTS = [
  { id: 'security', name: 'Security Scanner', category: 'Security', type: 'browser' },
  { id: 'accessibility', name: 'Accessibility Auditor', category: 'Accessibility', type: 'browser' },
  { id: 'performance', name: 'Performance Monitor', category: 'Performance', type: 'browser' },
  { id: 'api_contract', name: 'API Contract Validator', category: 'Quality', type: 'http' },
  { id: 'data_validation', name: 'Data Validator', category: 'Quality', type: 'http' },
  { id: 'dependency_risk', name: 'Dependency Risk Analyzer', category: 'Compliance', type: 'http' },
  { id: 'privacy_scanner', name: 'Privacy Scanner', category: 'Compliance', type: 'browser' },
  { id: 'compliance_auditor', name: 'Compliance Auditor', category: 'Compliance', type: 'http' },
  { id: 'ai_validator', name: 'AI Validator (OWASP LLM)', category: 'Security', type: 'browser' },
];

const CODE_AGENTS = [
  { id: 'source_code', name: 'Source Code Analyzer', category: 'Security', type: 'local', description: 'Semgrep, Bandit, Ruff' },
  { id: 'secret_scanner', name: 'Secret Scanner', category: 'Security', type: 'local', description: 'API keys, passwords, tokens' },
  { id: 'iac_scanner', name: 'IaC Scanner', category: 'Infrastructure', type: 'local', description: 'Terraform, K8s, Docker' },
];

export default function ScanForm({ onScanCreated }: ScanFormProps) {
  const [scanMode, setScanMode] = useState<ScanMode>('url');
  const [targetUrl, setTargetUrl] = useState('');
  const [targetPath, setTargetPath] = useState('');
  const [selectedAgents, setSelectedAgents] = useState<string[]>([]);
  const [outputFormat, setOutputFormat] = useState<'json' | 'html' | 'markdown' | 'sarif' | 'csv'>('json');

  const { createScan, isCreating, createError } = useHornsScan();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    const target = scanMode === 'url' ? targetUrl : targetPath;
    if (!target || selectedAgents.length === 0) {
      return;
    }

    try {
      const request: ScanRequest = {
        ...(scanMode === 'url' ? { target_url: targetUrl } : { target_path: targetPath }),
        agents: selectedAgents,
        output_format: outputFormat,
      };

      const scan = await createScan(request);
      onScanCreated?.(scan.scan_id);

      // Reset form
      setTargetUrl('');
      setTargetPath('');
      setSelectedAgents([]);
      setOutputFormat('json');
    } catch (error) {
      // Error is handled by the hook
      console.error('Failed to create scan:', error);
    }
  };

  const availableAgents = scanMode === 'url' ? URL_AGENTS : CODE_AGENTS;

  const toggleAgent = (agentId: string) => {
    setSelectedAgents((prev) =>
      prev.includes(agentId)
        ? prev.filter((id) => id !== agentId)
        : [...prev, agentId]
    );
  };

  const selectAll = () => {
    setSelectedAgents(availableAgents.map((a) => a.id));
  };

  const clearAll = () => {
    setSelectedAgents([]);
  };

  const handleScanModeChange = (newMode: ScanMode) => {
    setScanMode(newMode);
    setSelectedAgents([]); // Clear agents when switching mode
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Scan Mode Selector */}
      <div>
        <label className="block text-sm font-medium text-slate-300 mb-3">
          Scan Type
        </label>
        <div className="grid grid-cols-2 gap-3">
          <button
            type="button"
            onClick={() => handleScanModeChange('url')}
            className={`flex items-center justify-center gap-2 px-4 py-3 rounded-lg border-2 transition-all ${
              scanMode === 'url'
                ? 'bg-blue-500/20 border-blue-500 text-blue-400'
                : 'bg-slate-800 border-slate-600 text-slate-400 hover:border-slate-500'
            }`}
          >
            <Globe className="h-5 w-5" />
            <span className="font-medium">URL Scan</span>
          </button>
          <button
            type="button"
            onClick={() => handleScanModeChange('code')}
            className={`flex items-center justify-center gap-2 px-4 py-3 rounded-lg border-2 transition-all ${
              scanMode === 'code'
                ? 'bg-blue-500/20 border-blue-500 text-blue-400'
                : 'bg-slate-800 border-slate-600 text-slate-400 hover:border-slate-500'
            }`}
          >
            <Code className="h-5 w-5" />
            <span className="font-medium">Code Scan</span>
          </button>
        </div>
        <p className="text-xs text-slate-400 mt-2">
          {scanMode === 'url'
            ? 'Scan a live application (requires URL)'
            : 'Scan source code repository (requires local path)'}
        </p>
      </div>

      {/* Target Input (URL or Path) */}
      {scanMode === 'url' ? (
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Target URL
          </label>
          <input
            type="url"
            value={targetUrl}
            onChange={(e) => setTargetUrl(e.target.value)}
            placeholder="https://example.com"
            required
            className="w-full bg-slate-800 text-white px-4 py-3 rounded-lg border border-slate-600 focus:outline-none focus:border-blue-500 transition-colors"
          />
        </div>
      ) : (
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Code Repository Path
          </label>
          <input
            type="text"
            value={targetPath}
            onChange={(e) => setTargetPath(e.target.value)}
            placeholder="/path/to/repository or /app/code"
            required
            className="w-full bg-slate-800 text-white px-4 py-3 rounded-lg border border-slate-600 focus:outline-none focus:border-blue-500 transition-colors"
          />
          <p className="text-xs text-slate-400 mt-1">
            Path must be accessible by the agents-api container (use Docker volume mounts)
          </p>
        </div>
      )}

      {/* Agent Selection */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <label className="block text-sm font-medium text-slate-300">
            Testing Agents
          </label>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={selectAll}
              className="text-xs text-blue-400 hover:text-blue-300"
            >
              Select All
            </button>
            <span className="text-slate-600">|</span>
            <button
              type="button"
              onClick={clearAll}
              className="text-xs text-blue-400 hover:text-blue-300"
            >
              Clear
            </button>
          </div>
        </div>

        <div className="bg-slate-800 border border-slate-600 rounded-lg p-4 max-h-64 overflow-y-auto space-y-2">
          {availableAgents.map((agent) => (
            <label
              key={agent.id}
              className="flex items-center gap-3 text-sm text-slate-300 hover:bg-slate-700/50 p-2 rounded cursor-pointer transition-colors"
            >
              <input
                type="checkbox"
                checked={selectedAgents.includes(agent.id)}
                onChange={() => toggleAgent(agent.id)}
                className="w-4 h-4 rounded border-slate-600"
              />
              <Shield className="h-4 w-4 text-slate-400 flex-shrink-0" />
              <div className="flex-1">
                <div className="font-medium">{agent.name}</div>
                <div className="text-xs text-slate-500">
                  {agent.category}
                  {'description' in agent && ` • ${agent.description}`}
                </div>
              </div>
            </label>
          ))}
        </div>

        <p className="text-xs text-slate-400 mt-2">
          {selectedAgents.length} {selectedAgents.length === 1 ? 'agent' : 'agents'} selected
        </p>
      </div>

      {/* Output Format */}
      <div>
        <label className="block text-sm font-medium text-slate-300 mb-2">
          Output Format
        </label>
        <select
          value={outputFormat}
          onChange={(e) => setOutputFormat(e.target.value as any)}
          className="w-full bg-slate-800 text-white px-4 py-3 rounded-lg border border-slate-600 focus:outline-none focus:border-blue-500"
        >
          <option value="json">JSON</option>
          <option value="html">HTML Report</option>
          <option value="markdown">Markdown</option>
          <option value="sarif">SARIF</option>
          <option value="csv">CSV</option>
        </select>
      </div>

      {/* Error Message */}
      {createError && (
        <div className="bg-red-500/10 border border-red-500/50 rounded-lg p-4">
          <p className="text-red-400 text-sm">{createError}</p>
        </div>
      )}

      {/* Submit Button */}
      <button
        type="submit"
        disabled={isCreating || (scanMode === 'url' ? !targetUrl : !targetPath) || selectedAgents.length === 0}
        className="w-full bg-blue-500 hover:bg-blue-600 disabled:bg-slate-700 disabled:text-slate-500 text-white font-medium py-3 rounded-lg transition-colors flex items-center justify-center gap-2"
      >
        {isCreating ? (
          <>
            <Loader2 className="h-5 w-5 animate-spin" />
            Creating Scan...
          </>
        ) : (
          <>
            <Shield className="h-5 w-5" />
            Start Scan
          </>
        )}
      </button>
    </form>
  );
}
