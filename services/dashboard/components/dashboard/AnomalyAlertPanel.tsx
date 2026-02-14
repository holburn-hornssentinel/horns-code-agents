'use client';

import { useEffect } from 'react';
import { useDashboardStore } from '@/stores/dashboardStore';
import { AlertTriangle, X, CheckCircle } from 'lucide-react';
import type { AnomalyAlert } from '@/lib/anomaly/detector';

export function AnomalyAlertPanel() {
  const { anomalyAlerts, acknowledgeAlert, clearAcknowledgedAlerts } =
    useDashboardStore();

  useEffect(() => {
    // Fetch initial alerts
    const fetchAlerts = async () => {
      try {
        const response = await fetch('/api/anomalies');
        if (response.ok) {
          const data = await response.json();
          // Alerts will be added via SSE, so we don't need to add them here
        }
      } catch (error) {
        console.error('[AnomalyAlertPanel] Failed to fetch alerts:', error);
      }
    };

    fetchAlerts();
  }, []);

  const handleAcknowledge = async (id: string) => {
    try {
      const response = await fetch(`/api/anomalies/${id}/acknowledge`, {
        method: 'POST',
      });

      if (response.ok) {
        acknowledgeAlert(id);
      }
    } catch (error) {
      console.error('[AnomalyAlertPanel] Failed to acknowledge alert:', error);
    }
  };

  const activeAlerts = anomalyAlerts.filter((a) => !a.isAcknowledged);

  if (activeAlerts.length === 0) {
    return (
      <div className="rounded-lg border border-gray-800 bg-gray-900/50 p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <AlertTriangle className="h-5 w-5" />
            Anomaly Alerts
          </h3>
        </div>
        <div className="flex flex-col items-center justify-center py-8 text-center">
          <CheckCircle className="h-12 w-12 text-green-500 mb-4" />
          <p className="text-gray-400 mb-1">All clear!</p>
          <p className="text-sm text-gray-500">No active anomalies detected</p>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-lg border border-gray-800 bg-gray-900/50 p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-white flex items-center gap-2">
          <AlertTriangle className="h-5 w-5 text-yellow-400" />
          Anomaly Alerts
          <span className="ml-2 px-2 py-0.5 text-xs font-medium bg-yellow-500/20 text-yellow-400 rounded-full">
            {activeAlerts.length}
          </span>
        </h3>
        {anomalyAlerts.some((a) => a.isAcknowledged) && (
          <button
            onClick={() => clearAcknowledgedAlerts()}
            className="text-xs text-gray-400 hover:text-white transition-colors"
          >
            Clear acknowledged
          </button>
        )}
      </div>

      <div className="space-y-3">
        {activeAlerts.map((alert) => (
          <AlertCard
            key={alert.id}
            alert={alert}
            onAcknowledge={handleAcknowledge}
          />
        ))}
      </div>
    </div>
  );
}

function AlertCard({
  alert,
  onAcknowledge,
}: {
  alert: AnomalyAlert;
  onAcknowledge: (id: string) => void;
}) {
  const severityColors = {
    warning: 'border-yellow-500/30 bg-yellow-500/5',
    critical: 'border-red-500/30 bg-red-500/5',
  };

  const severityBadges = {
    warning: 'bg-yellow-500/20 text-yellow-400',
    critical: 'bg-red-500/20 text-red-400',
  };

  return (
    <div
      className={`rounded-lg border p-4 ${severityColors[alert.severity]}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <span
              className={`px-2 py-0.5 text-xs font-medium rounded ${severityBadges[alert.severity]}`}
            >
              {alert.severity.toUpperCase()}
            </span>
            <span className="text-xs text-gray-500">
              {formatRelativeTime(alert.detectedAt)}
            </span>
          </div>
          <h4 className="text-sm font-medium text-white mb-1">
            {alert.title}
          </h4>
          <p className="text-sm text-gray-400">{alert.description}</p>
          <div className="mt-2 flex gap-4 text-xs text-gray-500">
            <span>
              Current: <span className="text-white">{alert.currentValue.toFixed(2)}</span>
            </span>
            <span>
              Baseline: <span className="text-white">{alert.baselineValue.toFixed(2)}</span>
            </span>
            <span>
              Threshold: <span className="text-white">{alert.threshold}x</span>
            </span>
          </div>
        </div>
        <button
          onClick={() => onAcknowledge(alert.id)}
          className="p-1.5 rounded hover:bg-gray-800 text-gray-400 hover:text-white transition-colors"
          title="Acknowledge alert"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}

function formatRelativeTime(timestamp: number): string {
  const now = Date.now();
  const diff = now - timestamp;

  if (diff < 60000) {
    return 'Just now';
  }

  const minutes = Math.floor(diff / 60000);
  if (minutes < 60) {
    return `${minutes}m ago`;
  }

  const hours = Math.floor(minutes / 60);
  if (hours < 24) {
    return `${hours}h ago`;
  }

  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}
