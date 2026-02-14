'use client';

import { useDashboardStore } from '@/stores/dashboardStore';
import { Edit3, Check, RotateCcw, Activity } from 'lucide-react';

export function DashboardToolbar() {
  const { isEditMode, setEditMode, resetLayout, sseConnected, widgets } =
    useDashboardStore();

  const visibleCount = widgets.filter((w) => w.visible).length;
  const hiddenCount = widgets.filter((w) => !w.visible).length;

  return (
    <div className="mb-6 flex items-center justify-between rounded-lg border border-gray-800 bg-gray-900/50 p-4">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <Activity
            className={`h-5 w-5 ${
              sseConnected ? 'text-green-400' : 'text-gray-500'
            }`}
          />
          <span className="text-sm text-gray-400">
            {sseConnected ? 'Live updates active' : 'Connecting...'}
          </span>
        </div>

        <div className="h-4 w-px bg-gray-700" />

        <div className="text-sm text-gray-400">
          {visibleCount} visible
          {hiddenCount > 0 && <span className="text-gray-500"> · {hiddenCount} hidden</span>}
        </div>
      </div>

      <div className="flex items-center gap-2">
        {isEditMode && (
          <button
            onClick={() => {
              if (confirm('Reset all widgets to default layout?')) {
                resetLayout();
              }
            }}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-gray-700 bg-gray-800/50 text-sm text-gray-300 hover:bg-gray-800 hover:text-white transition-colors"
          >
            <RotateCcw className="h-4 w-4" />
            Reset Layout
          </button>
        )}

        <button
          onClick={() => setEditMode(!isEditMode)}
          className={`flex items-center gap-2 px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
            isEditMode
              ? 'bg-blue-600 hover:bg-blue-700 text-white'
              : 'border border-gray-700 bg-gray-800/50 text-gray-300 hover:bg-gray-800 hover:text-white'
          }`}
        >
          {isEditMode ? (
            <>
              <Check className="h-4 w-4" />
              Done
            </>
          ) : (
            <>
              <Edit3 className="h-4 w-4" />
              Customize
            </>
          )}
        </button>
      </div>
    </div>
  );
}
