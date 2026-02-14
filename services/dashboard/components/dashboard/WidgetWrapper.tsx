'use client';

import { GripVertical, Eye, EyeOff } from 'lucide-react';
import type { WidgetConfig } from '@/stores/dashboardStore';

interface WidgetWrapperProps {
  widget: WidgetConfig;
  isEditMode: boolean;
  onToggleVisibility?: (id: string) => void;
  children: React.ReactNode;
}

export function WidgetWrapper({
  widget,
  isEditMode,
  onToggleVisibility,
  children,
}: WidgetWrapperProps) {
  if (!widget.visible && !isEditMode) {
    return null;
  }

  return (
    <div
      className={`h-full ${
        !widget.visible && isEditMode ? 'opacity-50' : ''
      }`}
    >
      {isEditMode && (
        <div className="absolute top-2 right-2 z-10 flex items-center gap-2">
          <button
            onClick={() => onToggleVisibility?.(widget.id)}
            className="p-1.5 rounded bg-gray-800/90 text-gray-400 hover:text-white transition-colors"
            title={widget.visible ? 'Hide widget' : 'Show widget'}
          >
            {widget.visible ? (
              <Eye className="h-4 w-4" />
            ) : (
              <EyeOff className="h-4 w-4" />
            )}
          </button>
          <div
            className="p-1.5 rounded bg-gray-800/90 text-gray-400 cursor-move drag-handle"
            title="Drag to reposition"
          >
            <GripVertical className="h-4 w-4" />
          </div>
        </div>
      )}
      {children}
    </div>
  );
}
