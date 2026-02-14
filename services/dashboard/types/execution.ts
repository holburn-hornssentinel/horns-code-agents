/**
 * Execution tracking types for workflow execution history and analytics
 */

export type ExecutionStatus = 'running' | 'completed' | 'failed' | 'aborted';

export type TriggerType = 'manual' | 'scheduled' | 'api' | 'webhook';

export interface ExecutionRecord {
  id: string;
  workflowName: string;
  workflowSlug: string;
  status: ExecutionStatus;
  startedAt: number; // Unix timestamp
  completedAt?: number;
  durationMs?: number;
  stepCount: number;
  stepsCompleted: number;
  stepsFailed: number;
  model: string;
  totalCost: number;
  totalInputTokens: number;
  totalOutputTokens: number;
  error?: string;
  triggerType: TriggerType;
}

export type ActivityEventType =
  | 'execution_start'
  | 'execution_complete'
  | 'execution_fail'
  | 'cost_spike'
  | 'budget_warning'
  | 'agent_task'
  | 'api_call';

export type ActivitySeverity = 'info' | 'warning' | 'error';

export interface ActivityEvent {
  id: string;
  type: ActivityEventType;
  timestamp: number;
  title: string;
  description: string;
  metadata?: Record<string, unknown>;
  severity: ActivitySeverity;
}

export interface SuccessRateData {
  period: string; // ISO date string (YYYY-MM-DD)
  total: number;
  succeeded: number;
  failed: number;
  aborted: number;
  rate: number; // Success rate as percentage (0-100)
}

export interface ExecutionSummary {
  totalExecutions: number;
  successRate: number; // Percentage (0-100)
  avgDurationMs: number;
  totalCost: number;
  executionsToday: number;
  executionsThisWeek: number;
  recentFailures: ExecutionRecord[];
}
