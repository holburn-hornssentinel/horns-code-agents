/**
 * Scan Progress Component
 * Displays real-time scan progress with SSE
 */

'use client';

import { useEffect } from 'react';
import { Shield, Loader2, CheckCircle2, XCircle, Clock } from 'lucide-react';
import { useHornsScan } from '@/lib/hooks/useHornsScan';
import { useScanStream } from '@/lib/hooks/useScanStream';
import { useHornsScanStore } from '@/stores/hornsScanStore';

interface ScanProgressProps {
  scanId: string;
  onComplete?: () => void;
}

export default function ScanProgress({ scanId, onComplete }: ScanProgressProps) {
  const { getScanStatus } = useHornsScan();
  const { currentScanStatus } = useHornsScanStore();

  // Fetch initial status
  useEffect(() => {
    getScanStatus(scanId);
  }, [scanId, getScanStatus]);

  // Stream real-time updates
  const { isConnected, lastEvent } = useScanStream(scanId, {
    onEvent: (event) => {
      // Refresh status when we get events
      if (event.event === 'scan.progress' || event.event === 'scan.agent.completed') {
        getScanStatus(scanId);
      }
    },
    onComplete: () => {
      // Final status update
      getScanStatus(scanId);
      onComplete?.();
    },
  });

  if (!currentScanStatus) {
    return (
      <div className="bg-slate-800 rounded-lg p-6 text-center">
        <Loader2 className="h-8 w-8 animate-spin text-blue-400 mx-auto mb-2" />
        <p className="text-slate-400">Loading scan status...</p>
      </div>
    );
  }

  const progress = currentScanStatus.progress_percent || 0;
  const isComplete = currentScanStatus.status === 'completed';
  const isFailed = currentScanStatus.status === 'failed';
  const isRunning = currentScanStatus.status === 'running';

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-white">Scan Progress</h3>
          <p className="text-sm text-slate-400">{currentScanStatus.target_url}</p>
        </div>
        <div className="flex items-center gap-2">
          {isRunning && <Loader2 className="h-5 w-5 animate-spin text-blue-400" />}
          {isComplete && <CheckCircle2 className="h-5 w-5 text-green-400" />}
          {isFailed && <XCircle className="h-5 w-5 text-red-400" />}
          <span
            className={`text-sm font-medium ${
              isComplete ? 'text-green-400' : isFailed ? 'text-red-400' : 'text-blue-400'
            }`}
          >
            {currentScanStatus.status.toUpperCase()}
          </span>
        </div>
      </div>

      {/* Progress Bar */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-slate-400">Overall Progress</span>
          <span className="text-sm font-medium text-white">{progress}%</span>
        </div>
        <div className="w-full bg-slate-700 rounded-full h-2">
          <div
            className={`h-2 rounded-full transition-all duration-500 ${
              isComplete ? 'bg-green-500' : isFailed ? 'bg-red-500' : 'bg-blue-500'
            }`}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* Current Agent */}
      {currentScanStatus.current_agent && isRunning && (
        <div className="bg-slate-700/50 rounded-lg p-4">
          <div className="flex items-center gap-3">
            <Loader2 className="h-5 w-5 animate-spin text-blue-400" />
            <div>
              <p className="text-sm font-medium text-white">Currently Running</p>
              <p className="text-sm text-slate-400">{currentScanStatus.current_agent}</p>
            </div>
          </div>
        </div>
      )}

      {/* Agents List */}
      <div>
        <h4 className="text-sm font-medium text-slate-300 mb-3">Testing Agents</h4>
        <div className="space-y-2">
          {currentScanStatus.agents.map((agent) => {
            const isCurrent = agent === currentScanStatus.current_agent;
            return (
              <div
                key={agent}
                className={`flex items-center gap-3 p-3 rounded-lg ${
                  isCurrent ? 'bg-blue-500/10 border border-blue-500/30' : 'bg-slate-700/30'
                }`}
              >
                <Shield className={`h-4 w-4 ${isCurrent ? 'text-blue-400' : 'text-slate-500'}`} />
                <span className={`flex-1 text-sm ${isCurrent ? 'text-white font-medium' : 'text-slate-400'}`}>
                  {agent}
                </span>
                {isCurrent && <Loader2 className="h-4 w-4 animate-spin text-blue-400" />}
              </div>
            );
          })}
        </div>
      </div>

      {/* Metadata */}
      <div className="grid grid-cols-2 gap-4 pt-4 border-t border-slate-700">
        <div>
          <p className="text-xs text-slate-500 mb-1">Started</p>
          <p className="text-sm text-slate-300">
            {currentScanStatus.started_at
              ? new Date(currentScanStatus.started_at).toLocaleTimeString()
              : 'Not started'}
          </p>
        </div>
        {currentScanStatus.completed_at && (
          <div>
            <p className="text-xs text-slate-500 mb-1">Completed</p>
            <p className="text-sm text-slate-300">
              {new Date(currentScanStatus.completed_at).toLocaleTimeString()}
            </p>
          </div>
        )}
        {currentScanStatus.error && (
          <div className="col-span-2">
            <p className="text-xs text-red-400 mb-1">Error</p>
            <p className="text-sm text-red-300">{currentScanStatus.error}</p>
          </div>
        )}
      </div>

      {/* Connection Status */}
      <div className="flex items-center gap-2 text-xs text-slate-500">
        <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400' : 'bg-slate-600'}`} />
        {isConnected ? 'Connected to live updates' : 'Not connected'}
      </div>
    </div>
  );
}
