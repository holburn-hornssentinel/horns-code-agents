/**
 * Zustand store for execution tracking state
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type {
  ExecutionRecord,
  ActivityEvent,
  SuccessRateData,
  ExecutionSummary,
} from '@/types/execution';

interface ExecutionState {
  // State
  executions: ExecutionRecord[];
  summary: ExecutionSummary | null;
  successRates: SuccessRateData[];
  recentActivity: ActivityEvent[];
  isLoading: boolean;
  error: string | null;

  // Actions
  fetchExecutions: (filters?: {
    limit?: number;
    offset?: number;
    status?: string;
    since?: number;
  }) => Promise<void>;
  fetchSummary: () => Promise<void>;
  fetchSuccessRates: (days?: number) => Promise<void>;
  fetchRecentActivity: () => Promise<void>;
  recordExecution: (params: {
    workflowName: string;
    workflowSlug: string;
    model: string;
    stepCount: number;
    triggerType?: string;
  }) => Promise<ExecutionRecord | null>;
  updateExecution: (
    id: string,
    update: {
      status: 'completed' | 'failed' | 'aborted';
      results?: {
        stepsCompleted: number;
        stepsFailed: number;
        totalCost: number;
        totalInputTokens: number;
        totalOutputTokens: number;
      };
      error?: string;
    }
  ) => Promise<void>;
  reset: () => void;
}

/**
 * Create execution store with persistence
 */
export const useExecutionStore = create<ExecutionState>()(
  persist(
    (set, get) => ({
      executions: [],
      summary: null,
      successRates: [],
      recentActivity: [],
      isLoading: false,
      error: null,

      fetchExecutions: async (filters) => {
        set({ isLoading: true, error: null });

        try {
          const params = new URLSearchParams();
          if (filters?.limit) params.append('limit', filters.limit.toString());
          if (filters?.offset) params.append('offset', filters.offset.toString());
          if (filters?.status) params.append('status', filters.status);
          if (filters?.since) params.append('since', filters.since.toString());

          const response = await fetch(`/api/executions?${params.toString()}`);
          if (!response.ok) {
            throw new Error('Failed to fetch executions');
          }

          const data = await response.json();
          set({ executions: data.executions, isLoading: false });
        } catch (error) {
          console.error('[ExecutionStore] Failed to fetch executions:', error);
          set({
            error: error instanceof Error ? error.message : 'Unknown error',
            isLoading: false,
          });
        }
      },

      fetchSummary: async () => {
        set({ isLoading: true, error: null });

        try {
          const response = await fetch('/api/executions/summary');
          if (!response.ok) {
            throw new Error('Failed to fetch summary');
          }

          const data = await response.json();
          set({ summary: data.summary, isLoading: false });
        } catch (error) {
          console.error('[ExecutionStore] Failed to fetch summary:', error);
          set({
            error: error instanceof Error ? error.message : 'Unknown error',
            isLoading: false,
          });
        }
      },

      fetchSuccessRates: async (days = 30) => {
        set({ isLoading: true, error: null });

        try {
          const response = await fetch(`/api/executions/success-rates?days=${days}`);
          if (!response.ok) {
            throw new Error('Failed to fetch success rates');
          }

          const data = await response.json();
          set({ successRates: data.successRates, isLoading: false });
        } catch (error) {
          console.error('[ExecutionStore] Failed to fetch success rates:', error);
          set({
            error: error instanceof Error ? error.message : 'Unknown error',
            isLoading: false,
          });
        }
      },

      fetchRecentActivity: async () => {
        set({ isLoading: true, error: null });

        try {
          // Get recent activity from recent executions
          const response = await fetch('/api/executions?limit=15');
          if (!response.ok) {
            throw new Error('Failed to fetch recent activity');
          }

          const data = await response.json();
          const executions: ExecutionRecord[] = data.executions;

          // Convert executions to activity events
          const events: ActivityEvent[] = executions.map((execution) => {
            if (execution.status === 'completed') {
              return {
                id: `${execution.id}-complete`,
                type: 'execution_complete' as const,
                timestamp: execution.completedAt || execution.startedAt,
                title: `${execution.workflowName} completed`,
                description: `Executed ${execution.stepsCompleted} steps in ${formatDuration(execution.durationMs || 0)}`,
                severity: 'info' as const,
                metadata: { executionId: execution.id },
              };
            } else if (execution.status === 'failed') {
              return {
                id: `${execution.id}-fail`,
                type: 'execution_fail' as const,
                timestamp: execution.completedAt || execution.startedAt,
                title: `${execution.workflowName} failed`,
                description: execution.error || 'Execution failed',
                severity: 'error' as const,
                metadata: { executionId: execution.id },
              };
            } else {
              return {
                id: `${execution.id}-start`,
                type: 'execution_start' as const,
                timestamp: execution.startedAt,
                title: `${execution.workflowName} started`,
                description: `Running ${execution.stepCount} steps with ${execution.model}`,
                severity: 'info' as const,
                metadata: { executionId: execution.id },
              };
            }
          });

          set({ recentActivity: events, isLoading: false });
        } catch (error) {
          console.error('[ExecutionStore] Failed to fetch recent activity:', error);
          set({
            error: error instanceof Error ? error.message : 'Unknown error',
            isLoading: false,
          });
        }
      },

      recordExecution: async (params) => {
        try {
          const response = await fetch('/api/executions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(params),
          });

          if (!response.ok) {
            throw new Error('Failed to record execution');
          }

          const data = await response.json();
          const execution: ExecutionRecord = data.execution;

          // Add to local state
          set((state) => ({
            executions: [execution, ...state.executions].slice(0, 50),
          }));

          // Refresh summary and activity
          get().fetchSummary();
          get().fetchRecentActivity();

          return execution;
        } catch (error) {
          console.error('[ExecutionStore] Failed to record execution:', error);
          return null;
        }
      },

      updateExecution: async (id, update) => {
        try {
          const response = await fetch(`/api/executions/${id}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(update),
          });

          if (!response.ok) {
            throw new Error('Failed to update execution');
          }

          const data = await response.json();
          const updatedExecution: ExecutionRecord = data.execution;

          // Update in local state
          set((state) => ({
            executions: state.executions.map((e) =>
              e.id === id ? updatedExecution : e
            ),
          }));

          // Refresh summary and activity
          get().fetchSummary();
          get().fetchRecentActivity();
          get().fetchSuccessRates();
        } catch (error) {
          console.error('[ExecutionStore] Failed to update execution:', error);
        }
      },

      reset: () => {
        set({
          executions: [],
          summary: null,
          successRates: [],
          recentActivity: [],
          isLoading: false,
          error: null,
        });
      },
    }),
    {
      name: 'execution-store',
      // Only persist last 50 executions (cache)
      partialize: (state) => ({
        executions: state.executions.slice(0, 50),
      }),
      // Fetch fresh data after rehydration
      onRehydrateStorage: () => (state) => {
        if (state) {
          // Fetch fresh summary and activity on load
          state.fetchSummary();
          state.fetchSuccessRates();
          state.fetchRecentActivity();
        }
      },
    }
  )
);

function formatDuration(ms: number): string {
  if (ms < 1000) {
    return `${ms}ms`;
  }
  if (ms < 60000) {
    return `${(ms / 1000).toFixed(1)}s`;
  }
  return `${(ms / 60000).toFixed(1)}m`;
}
