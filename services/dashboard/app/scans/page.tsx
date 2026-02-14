/**
 * Scans Page
 * Main page for creating and viewing scans
 */

'use client';

import { useState } from 'react';
import { Shield, History, Play } from 'lucide-react';
import ScanForm from '@/components/scans/ScanForm';
import ScanProgress from '@/components/scans/ScanProgress';
import ScanResults from '@/components/scans/ScanResults';
import { useHornsScanStore } from '@/stores/hornsScanStore';

type View = 'create' | 'progress' | 'results' | 'history';

export default function ScansPage() {
  const [view, setView] = useState<View>('create');
  const [activeScanId, setActiveScanId] = useState<string | null>(null);
  const { currentScan, currentScanStatus } = useHornsScanStore();

  const handleScanCreated = (scanId: string) => {
    setActiveScanId(scanId);
    setView('progress');
  };

  const handleScanComplete = () => {
    if (activeScanId) {
      setView('results');
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-2">
            <Shield className="h-8 w-8 text-blue-400" />
            <h1 className="text-3xl font-bold text-white">Horns Security Scanner</h1>
          </div>
          <p className="text-slate-400">
            Comprehensive testing with 18 specialized agents for security, accessibility, performance, and compliance
          </p>
        </div>

        {/* Tab Navigation */}
        <div className="flex gap-2 mb-6 border-b border-slate-800">
          <button
            onClick={() => setView('create')}
            className={`flex items-center gap-2 px-4 py-3 text-sm font-medium transition-colors border-b-2 ${
              view === 'create'
                ? 'text-blue-400 border-blue-400'
                : 'text-slate-400 border-transparent hover:text-slate-300'
            }`}
          >
            <Play className="h-4 w-4" />
            New Scan
          </button>
          {activeScanId && (
            <>
              <button
                onClick={() => setView('progress')}
                className={`flex items-center gap-2 px-4 py-3 text-sm font-medium transition-colors border-b-2 ${
                  view === 'progress'
                    ? 'text-blue-400 border-blue-400'
                    : 'text-slate-400 border-transparent hover:text-slate-300'
                }`}
              >
                <Shield className="h-4 w-4" />
                Progress
              </button>
              {currentScanStatus?.status === 'completed' && (
                <button
                  onClick={() => setView('results')}
                  className={`flex items-center gap-2 px-4 py-3 text-sm font-medium transition-colors border-b-2 ${
                    view === 'results'
                      ? 'text-blue-400 border-blue-400'
                      : 'text-slate-400 border-transparent hover:text-slate-300'
                  }`}
                >
                  <History className="h-4 w-4" />
                  Results
                </button>
              )}
            </>
          )}
        </div>

        {/* Content */}
        <div>
          {view === 'create' && (
            <div className="max-w-2xl">
              <div className="bg-slate-900 rounded-lg border border-slate-800 p-6">
                <h2 className="text-xl font-semibold text-white mb-4">Create New Scan</h2>
                <ScanForm onScanCreated={handleScanCreated} />
              </div>
            </div>
          )}

          {view === 'progress' && activeScanId && (
            <div className="max-w-4xl">
              <ScanProgress scanId={activeScanId} onComplete={handleScanComplete} />
            </div>
          )}

          {view === 'results' && activeScanId && (
            <div>
              <ScanResults scanId={activeScanId} />
            </div>
          )}

          {view === 'history' && (
            <div className="bg-slate-900 rounded-lg border border-slate-800 p-6">
              <h2 className="text-xl font-semibold text-white mb-4">Scan History</h2>
              <p className="text-slate-400">History view coming soon...</p>
            </div>
          )}
        </div>

        {/* Info Box */}
        <div className="mt-8 bg-blue-500/10 border border-blue-500/30 rounded-lg p-4">
          <h3 className="text-sm font-medium text-blue-400 mb-2">Available Testing Agents</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-2 text-xs text-slate-400">
            <div>• Security Scanner</div>
            <div>• Accessibility Auditor</div>
            <div>• Performance Monitor</div>
            <div>• API Contract Validator</div>
            <div>• Data Validator</div>
            <div>• Privacy Scanner</div>
            <div>• Compliance Auditor</div>
            <div>• Dependency Risk Analyzer</div>
            <div>• AI Validator (OWASP LLM)</div>
          </div>
        </div>
      </div>
    </div>
  );
}
