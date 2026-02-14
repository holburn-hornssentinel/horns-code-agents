/**
 * Zustand store for dashboard widget configuration and layout
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { AnomalyAlert } from '@/lib/anomaly/detector';

export type WidgetType =
  | 'metrics'
  | 'activity'
  | 'success-rate'
  | 'spending'
  | 'smart-recommendations'
  | 'anomaly-alerts'
  | 'cost-breakdown';

export interface WidgetLayout {
  x: number;
  y: number;
  w: number;
  h: number;
  minW?: number;
  minH?: number;
}

export interface WidgetConfig {
  id: string;
  type: WidgetType;
  title: string;
  visible: boolean;
  layout: WidgetLayout;
}

interface DashboardState {
  // State
  widgets: WidgetConfig[];
  isEditMode: boolean;
  sseConnected: boolean;
  anomalyAlerts: AnomalyAlert[];

  // Actions
  updateWidgetLayout: (id: string, layout: WidgetLayout) => void;
  toggleWidgetVisibility: (id: string) => void;
  setEditMode: (isEditMode: boolean) => void;
  resetLayout: () => void;
  setSseConnected: (connected: boolean) => void;
  addAnomalyAlert: (alert: AnomalyAlert) => void;
  acknowledgeAlert: (id: string) => void;
  clearAcknowledgedAlerts: () => void;
}

// Default widget configurations
const DEFAULT_WIDGETS: WidgetConfig[] = [
  {
    id: 'metrics',
    type: 'metrics',
    title: 'Key Metrics',
    visible: true,
    layout: { x: 0, y: 0, w: 12, h: 2, minW: 6, minH: 2 },
  },
  {
    id: 'activity',
    type: 'activity',
    title: 'Activity Timeline',
    visible: true,
    layout: { x: 0, y: 2, w: 8, h: 4, minW: 4, minH: 3 },
  },
  {
    id: 'success-rate',
    type: 'success-rate',
    title: 'Success Rate',
    visible: true,
    layout: { x: 8, y: 2, w: 4, h: 4, minW: 3, minH: 3 },
  },
  {
    id: 'spending',
    type: 'spending',
    title: 'Spending Trend',
    visible: true,
    layout: { x: 0, y: 6, w: 6, h: 4, minW: 4, minH: 3 },
  },
  {
    id: 'smart-recommendations',
    type: 'smart-recommendations',
    title: 'Smart Recommendations',
    visible: true,
    layout: { x: 6, y: 6, w: 6, h: 4, minW: 4, minH: 3 },
  },
  {
    id: 'anomaly-alerts',
    type: 'anomaly-alerts',
    title: 'Anomaly Alerts',
    visible: true,
    layout: { x: 0, y: 10, w: 12, h: 3, minW: 6, minH: 2 },
  },
  {
    id: 'cost-breakdown',
    type: 'cost-breakdown',
    title: 'Cost Breakdown',
    visible: false,
    layout: { x: 0, y: 13, w: 6, h: 4, minW: 4, minH: 3 },
  },
];

/**
 * Create dashboard store with persistence
 */
export const useDashboardStore = create<DashboardState>()(
  persist(
    (set, get) => ({
      widgets: DEFAULT_WIDGETS,
      isEditMode: false,
      sseConnected: false,
      anomalyAlerts: [],

      updateWidgetLayout: (id, layout) => {
        set((state) => ({
          widgets: state.widgets.map((widget) =>
            widget.id === id ? { ...widget, layout } : widget
          ),
        }));
      },

      toggleWidgetVisibility: (id) => {
        set((state) => ({
          widgets: state.widgets.map((widget) =>
            widget.id === id ? { ...widget, visible: !widget.visible } : widget
          ),
        }));
      },

      setEditMode: (isEditMode) => {
        set({ isEditMode });
      },

      resetLayout: () => {
        set({
          widgets: DEFAULT_WIDGETS.map((w) => ({ ...w })),
        });
      },

      setSseConnected: (connected) => {
        set({ sseConnected: connected });
      },

      addAnomalyAlert: (alert) => {
        set((state) => {
          // Check if alert already exists
          const exists = state.anomalyAlerts.some((a) => a.id === alert.id);
          if (exists) {
            return state;
          }

          return {
            anomalyAlerts: [alert, ...state.anomalyAlerts],
          };
        });
      },

      acknowledgeAlert: (id) => {
        set((state) => ({
          anomalyAlerts: state.anomalyAlerts.map((alert) =>
            alert.id === id ? { ...alert, isAcknowledged: true } : alert
          ),
        }));
      },

      clearAcknowledgedAlerts: () => {
        set((state) => ({
          anomalyAlerts: state.anomalyAlerts.filter((a) => !a.isAcknowledged),
        }));
      },
    }),
    {
      name: 'dashboard-store',
      // Persist widgets and edit mode, but not SSE connection or alerts
      partialize: (state) => ({
        widgets: state.widgets,
        isEditMode: state.isEditMode,
      }),
    }
  )
);
