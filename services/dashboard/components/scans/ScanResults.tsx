/**
 * Scan Results Component
 * Displays scan results with findings and metrics
 */

'use client';

import { useEffect, useState } from 'react';
import { Shield, CheckCircle2, XCircle, AlertTriangle, Download, ExternalLink } from 'lucide-react';
import { useHornsScan } from '@/lib/hooks/useHornsScan';
import type { ScanResultsResponse, AgentResult } from '@/lib/agents-api/types';

interface ScanResultsProps {
  scanId: string;
}

export default function ScanResults({ scanId }: ScanResultsProps) {
  const { getScanResults } = useHornsScan();
  const [results, setResults] = useState<ScanResultsResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null);

  useEffect(() => {
    const fetchResults = async () => {
      setIsLoading(true);
      try {
        const data = await getScanResults(scanId);
        setResults(data);
      } catch (error) {
        console.error('Failed to fetch results:', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchResults();
  }, [scanId, getScanResults]);

  if (isLoading) {
    return (
      <div className="bg-slate-800 rounded-lg p-8 text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4" />
        <p className="text-slate-400">Loading results...</p>
      </div>
    );
  }

  if (!results) {
    return (
      <div className="bg-slate-800 rounded-lg p-8 text-center">
        <XCircle className="h-12 w-12 text-red-400 mx-auto mb-4" />
        <p className="text-slate-400">Failed to load results</p>
      </div>
    );
  }

  const selectedAgentResults = selectedAgent
    ? results.results.find((r) => r.agent === selectedAgent)
    : null;

  return (
    <div className="space-y-6">
      {/* Summary */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Scan Summary</h3>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <p className="text-sm text-slate-400 mb-1">Target URL</p>
            <p className="text-sm text-white font-medium truncate">{results.target_url}</p>
          </div>
          <div>
            <p className="text-sm text-slate-400 mb-1">Agents Run</p>
            <p className="text-sm text-white font-medium">{results.agents_run}</p>
          </div>
          <div>
            <p className="text-sm text-slate-400 mb-1">Total Findings</p>
            <p className="text-sm text-white font-medium">{results.total_findings}</p>
          </div>
          <div>
            <p className="text-sm text-slate-400 mb-1">Runtime</p>
            <p className="text-sm text-white font-medium">{results.total_runtime_seconds}s</p>
          </div>
        </div>

        {/* Report Downloads */}
        {Object.keys(results.report_urls).length > 0 && (
          <div className="mt-6 pt-6 border-t border-slate-700">
            <p className="text-sm text-slate-400 mb-3">Download Reports</p>
            <div className="flex flex-wrap gap-2">
              {Object.entries(results.report_urls).map(([format, url]) =>
                url ? (
                  <a
                    key={format}
                    href={url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white text-sm rounded-lg transition-colors"
                  >
                    <Download className="h-4 w-4" />
                    {format.toUpperCase()}
                    <ExternalLink className="h-3 w-3" />
                  </a>
                ) : null
              )}
            </div>
          </div>
        )}
      </div>

      {/* Agent Results */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Agent Results</h3>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Agent List */}
          <div className="lg:col-span-1 space-y-2">
            {results.results.map((result) => (
              <button
                key={result.agent}
                onClick={() => setSelectedAgent(result.agent)}
                className={`w-full flex items-center gap-3 p-3 rounded-lg text-left transition-colors ${
                  selectedAgent === result.agent
                    ? 'bg-blue-500/20 border border-blue-500/50'
                    : 'bg-slate-700/30 hover:bg-slate-700/50'
                }`}
              >
                {result.status === 'success' ? (
                  <CheckCircle2 className="h-5 w-5 text-green-400 flex-shrink-0" />
                ) : result.status === 'failure' ? (
                  <XCircle className="h-5 w-5 text-red-400 flex-shrink-0" />
                ) : (
                  <AlertTriangle className="h-5 w-5 text-yellow-400 flex-shrink-0" />
                )}
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-white truncate">{result.agent}</p>
                  <p className="text-xs text-slate-400">{result.findings_count} findings</p>
                </div>
              </button>
            ))}
          </div>

          {/* Agent Details */}
          <div className="lg:col-span-2">
            {selectedAgentResults ? (
              <div className="bg-slate-700/30 rounded-lg p-4 space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="text-base font-medium text-white">{selectedAgentResults.agent}</h4>
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-medium ${
                      selectedAgentResults.status === 'success'
                        ? 'bg-green-500/20 text-green-400'
                        : selectedAgentResults.status === 'failure'
                        ? 'bg-red-500/20 text-red-400'
                        : 'bg-yellow-500/20 text-yellow-400'
                    }`}
                  >
                    {selectedAgentResults.status}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-xs text-slate-400 mb-1">Runtime</p>
                    <p className="text-sm text-white">{selectedAgentResults.runtime_seconds}s</p>
                  </div>
                  <div>
                    <p className="text-xs text-slate-400 mb-1">Findings</p>
                    <p className="text-sm text-white">{selectedAgentResults.findings_count}</p>
                  </div>
                </div>

                {selectedAgentResults.severity_breakdown && (
                  <div>
                    <p className="text-xs text-slate-400 mb-2">Severity Breakdown</p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(selectedAgentResults.severity_breakdown).map(([severity, count]) => (
                        <span
                          key={severity}
                          className="px-2 py-1 bg-slate-800 rounded text-xs text-slate-300"
                        >
                          {severity}: {count}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {selectedAgentResults.summary && (
                  <div>
                    <p className="text-xs text-slate-400 mb-2">Summary</p>
                    <p className="text-sm text-slate-300">{selectedAgentResults.summary}</p>
                  </div>
                )}

                {selectedAgentResults.error && (
                  <div className="bg-red-500/10 border border-red-500/50 rounded p-3">
                    <p className="text-xs text-red-400 mb-1">Error</p>
                    <p className="text-sm text-red-300">{selectedAgentResults.error}</p>
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-slate-700/30 rounded-lg p-8 text-center">
                <Shield className="h-12 w-12 text-slate-600 mx-auto mb-3" />
                <p className="text-slate-400">Select an agent to view details</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
