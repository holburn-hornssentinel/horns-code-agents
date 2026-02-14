'use client';

import { useEffect, useState } from 'react';
import { useExecutionStore } from '@/stores/executionStore';
import type { ActivityEvent } from '@/types/execution';
import {
  CheckCircle2,
  XCircle,
  PlayCircle,
  AlertTriangle,
  DollarSign,
  Activity,
  Info,
} from 'lucide-react';

const EVENT_ICONS = {
  execution_start: PlayCircle,
  execution_complete: CheckCircle2,
  execution_fail: XCircle,
  cost_spike: DollarSign,
  budget_warning: AlertTriangle,
  agent_task: Activity,
  api_call: Info,
};

const SEVERITY_COLORS = {
  info: 'text-blue-400 bg-blue-500/10',
  warning: 'text-yellow-400 bg-yellow-500/10',
  error: 'text-red-400 bg-red-500/10',
};

export function ActivityTimeline() {
  const { recentActivity, fetchRecentActivity, isLoading } = useExecutionStore();
  const [displayCount, setDisplayCount] = useState(15);

  useEffect(() => {
    fetchRecentActivity();
  }, [fetchRecentActivity]);

  if (isLoading && recentActivity.length === 0) {
    return (
      <div className="rounded-lg border border-gray-800 bg-gray-900/50 p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Activity Timeline</h3>
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
        </div>
      </div>
    );
  }

  if (recentActivity.length === 0) {
    return (
      <div className="rounded-lg border border-gray-800 bg-gray-900/50 p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Activity Timeline</h3>
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <Activity className="h-12 w-12 text-gray-600 mb-4" />
          <p className="text-gray-400 mb-1">No activity yet</p>
          <p className="text-sm text-gray-500">
            Run a workflow to see execution history
          </p>
        </div>
      </div>
    );
  }

  const visibleEvents = recentActivity.slice(0, displayCount);
  const hasMore = recentActivity.length > displayCount;

  return (
    <div className="rounded-lg border border-gray-800 bg-gray-900/50 p-6">
      <h3 className="text-lg font-semibold text-white mb-4">Activity Timeline</h3>

      <div className="space-y-4">
        {visibleEvents.map((event, index) => (
          <ActivityItem
            key={event.id}
            event={event}
            isLast={index === visibleEvents.length - 1 && !hasMore}
          />
        ))}
      </div>

      {hasMore && (
        <button
          onClick={() => setDisplayCount((prev) => prev + 15)}
          className="mt-4 w-full rounded-lg border border-gray-700 bg-gray-800/50 px-4 py-2 text-sm text-gray-300 hover:bg-gray-800 hover:text-white transition-colors"
        >
          Show more
        </button>
      )}
    </div>
  );
}

function ActivityItem({
  event,
  isLast,
}: {
  event: ActivityEvent;
  isLast: boolean;
}) {
  const Icon = EVENT_ICONS[event.type] || Info;
  const colorClass = SEVERITY_COLORS[event.severity];

  return (
    <div className="relative flex gap-4">
      {/* Timeline line */}
      {!isLast && (
        <div className="absolute left-4 top-8 bottom-0 w-px bg-gray-800" />
      )}

      {/* Icon */}
      <div
        className={`relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${colorClass}`}
      >
        <Icon className="h-4 w-4" />
      </div>

      {/* Content */}
      <div className="flex-1 pb-4">
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1">
            <p className="text-sm font-medium text-white">{event.title}</p>
            <p className="text-sm text-gray-400 mt-0.5">{event.description}</p>
          </div>
          <time className="text-xs text-gray-500 whitespace-nowrap">
            {formatRelativeTime(event.timestamp)}
          </time>
        </div>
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
  if (days < 7) {
    return `${days}d ago`;
  }

  return new Date(timestamp).toLocaleDateString();
}
