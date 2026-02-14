'use client';

/**
 * Hero metrics cards showing key KPIs at a glance
 */

import {
  TrendingUp,
  TrendingDown,
  DollarSign,
  Workflow,
  Zap,
  PlayCircle,
  CheckCircle2,
  Timer,
} from 'lucide-react';
import { useRouterStore } from '@/stores/routerStore';
import { useExecutionStore } from '@/stores/executionStore';
import { useEffect } from 'react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ComponentType<{ className?: string }>;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  color: string;
}

function MetricCard({ title, value, subtitle, icon: Icon, trend, trendValue, color }: MetricCardProps) {
  const trendColors = {
    up: 'text-green-400',
    down: 'text-red-400',
    neutral: 'text-slate-400',
  };

  const bgColors = {
    blue: 'bg-blue-500/10 border-blue-500/20',
    green: 'bg-green-500/10 border-green-500/20',
    purple: 'bg-purple-500/10 border-purple-500/20',
    orange: 'bg-orange-500/10 border-orange-500/20',
    cyan: 'bg-cyan-500/10 border-cyan-500/20',
    emerald: 'bg-emerald-500/10 border-emerald-500/20',
  };

  const iconColors = {
    blue: 'text-blue-400',
    green: 'text-green-400',
    purple: 'text-purple-400',
    orange: 'text-orange-400',
    cyan: 'text-cyan-400',
    emerald: 'text-emerald-400',
  };

  return (
    <div className={`${bgColors[color as keyof typeof bgColors]} border rounded-lg p-4 hover:border-opacity-40 transition-all hover:-translate-y-0.5`}>
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <Icon className={`h-5 w-5 ${iconColors[color as keyof typeof iconColors]}`} />
          <span className="text-sm font-medium text-slate-400">{title}</span>
        </div>
        {trend && trendValue && (
          <div className={`flex items-center gap-1 text-xs ${trendColors[trend]}`}>
            {trend === 'up' ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
            <span>{trendValue}</span>
          </div>
        )}
      </div>
      <div className="space-y-1">
        <div className="text-2xl font-semibold text-white">{value}</div>
        {subtitle && <div className="text-xs text-slate-400">{subtitle}</div>}
      </div>
    </div>
  );
}

interface MetricsCardsProps {
  workflowCount: number;
  advancedWorkflowCount: number;
}

export function MetricsCards({ workflowCount, advancedWorkflowCount }: MetricsCardsProps) {
  const { budgetStatus, usageHistory } = useRouterStore();
  const { summary, fetchSummary } = useExecutionStore();

  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  // Calculate this week's cost
  const now = new Date();
  const sevenDaysAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
  const weekCost = usageHistory
    .filter(record => new Date(record.timestamp) >= sevenDaysAgo)
    .reduce((sum, record) => sum + record.cost, 0);

  // Budget percentage (with fallback for undefined values)
  const used = budgetStatus?.used ?? 0;
  const limit = budgetStatus?.limit ?? 0;
  const remaining = budgetStatus?.remaining ?? 0;
  const budgetUsed = limit > 0 ? Math.round((used / limit) * 100) : 0;

  // Format currency with default value
  const formatCost = (cost: number = 0) => `$${cost.toFixed(2)}`;

  // Format duration
  const formatDuration = (ms: number = 0) => {
    if (ms < 1000) return `${ms}ms`;
    if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
    return `${(ms / 60000).toFixed(1)}m`;
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <MetricCard
        title="Budget Status"
        value={`${budgetUsed}%`}
        subtitle={`${formatCost(used)} / ${formatCost(limit)}`}
        icon={DollarSign}
        trend={budgetUsed > 80 ? 'down' : budgetUsed > 50 ? 'neutral' : 'up'}
        trendValue={`${formatCost(remaining)} left`}
        color="green"
      />

      <MetricCard
        title="This Week"
        value={formatCost(weekCost)}
        subtitle={`Last 7 days spending`}
        icon={TrendingUp}
        color="blue"
      />

      <MetricCard
        title="Executions"
        value={summary?.totalExecutions ?? 0}
        subtitle={`${summary?.executionsToday ?? 0} today`}
        icon={PlayCircle}
        color="cyan"
      />

      <MetricCard
        title="Success Rate"
        value={`${(summary?.successRate ?? 0).toFixed(1)}%`}
        subtitle={`${summary?.totalExecutions ?? 0} total runs`}
        icon={CheckCircle2}
        trend={
          !summary ? 'neutral' : summary.successRate >= 90 ? 'up' : summary.successRate >= 70 ? 'neutral' : 'down'
        }
        trendValue={
          !summary
            ? 'No data'
            : summary.successRate >= 90
            ? 'Excellent'
            : summary.successRate >= 70
            ? 'Good'
            : 'Needs attention'
        }
        color="emerald"
      />

      <MetricCard
        title="Avg Duration"
        value={formatDuration(summary?.avgDurationMs ?? 0)}
        subtitle={`Average execution time`}
        icon={Timer}
        color="purple"
      />

      <MetricCard
        title="Total Workflows"
        value={workflowCount}
        subtitle={`${advancedWorkflowCount} advanced`}
        icon={Workflow}
        color="orange"
      />
    </div>
  );
}
