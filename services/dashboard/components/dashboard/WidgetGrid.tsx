'use client';

import { useMemo, useCallback, useRef, useEffect, useState } from 'react';
import { ResponsiveGridLayout } from 'react-grid-layout';
import { useDashboardStore } from '@/stores/dashboardStore';
import { WidgetWrapper } from './WidgetWrapper';
import { MetricsCards } from './MetricsCards';
import { ActivityTimeline } from './ActivityTimeline';
import { SuccessRateChart } from './SuccessRateChart';
import { SpendingChart } from '../router/SpendingChart';
import SmartWidget from './SmartWidget';
import { AnomalyAlertPanel } from './AnomalyAlertPanel';
import { CostBreakdownChart } from './CostBreakdownChart';

import 'react-grid-layout/css/styles.css';

// Layout item type
interface LayoutItem {
  i: string;
  x: number;
  y: number;
  w: number;
  h: number;
  minW?: number;
  minH?: number;
}

interface WidgetGridProps {
  workflowCount: number;
  advancedWorkflowCount: number;
}

export function WidgetGrid({
  workflowCount,
  advancedWorkflowCount,
}: WidgetGridProps) {
  const {
    widgets,
    isEditMode,
    updateWidgetLayout,
    toggleWidgetVisibility,
  } = useDashboardStore();

  const [containerWidth, setContainerWidth] = useState(1200);
  const containerRef = useRef<HTMLDivElement>(null);

  // Track container width for responsive grid
  useEffect(() => {
    if (!containerRef.current) return;

    const updateWidth = () => {
      if (containerRef.current) {
        setContainerWidth(containerRef.current.offsetWidth);
      }
    };

    updateWidth();
    window.addEventListener('resize', updateWidth);
    return () => window.removeEventListener('resize', updateWidth);
  }, []);

  // Convert widgets to react-grid-layout format
  const layouts = useMemo(() => {
    const lg: LayoutItem[] = widgets.map((widget) => ({
      i: widget.id,
      x: widget.layout.x,
      y: widget.layout.y,
      w: widget.layout.w,
      h: widget.layout.h,
      minW: widget.layout.minW,
      minH: widget.layout.minH,
    }));

    return { lg };
  }, [widgets]);

  const handleLayoutChange = useCallback(
    (layout: any, layouts: any) => {
      if (!isEditMode) return;

      // Use the 'lg' layout since that's what we're tracking
      const newLayout = layouts?.lg || layout;

      if (!newLayout) return;

      newLayout.forEach((item: any) => {
        const widget = widgets.find((w) => w.id === item.i);
        if (widget) {
          const hasChanged =
            widget.layout.x !== item.x ||
            widget.layout.y !== item.y ||
            widget.layout.w !== item.w ||
            widget.layout.h !== item.h;

          if (hasChanged) {
            updateWidgetLayout(item.i, {
              x: item.x,
              y: item.y,
              w: item.w,
              h: item.h,
              minW: widget.layout.minW,
              minH: widget.layout.minH,
            });
          }
        }
      });
    },
    [isEditMode, widgets, updateWidgetLayout]
  );

  const renderWidget = useCallback(
    (widgetId: string) => {
      const widget = widgets.find((w) => w.id === widgetId);
      if (!widget) return null;

      return (
        <div key={widgetId}>
          <WidgetWrapper
            widget={widget}
            isEditMode={isEditMode}
            onToggleVisibility={toggleWidgetVisibility}
          >
            {renderWidgetContent(widget.type, {
              workflowCount,
              advancedWorkflowCount,
            })}
          </WidgetWrapper>
        </div>
      );
    },
    [widgets, isEditMode, toggleWidgetVisibility, workflowCount, advancedWorkflowCount]
  );

  return (
    <div ref={containerRef} className="w-full">
      <ResponsiveGridLayout
        className="layout"
        layouts={layouts}
        breakpoints={{ lg: 1024, md: 768, sm: 640, xs: 0 }}
        cols={{ lg: 12, md: 10, sm: 6, xs: 4 }}
        rowHeight={80}
        width={containerWidth}
        onLayoutChange={handleLayoutChange}
        margin={[16, 16]}
        containerPadding={[0, 0]}
        {...(isEditMode && {
          draggableHandle: '.drag-handle',
        })}
        {...(!isEditMode && {
          isDraggable: false,
          isResizable: false,
        })}
      >
        {widgets.map((widget) => renderWidget(widget.id))}
      </ResponsiveGridLayout>
    </div>
  );
}

function renderWidgetContent(
  type: string,
  props: { workflowCount: number; advancedWorkflowCount: number }
) {
  switch (type) {
    case 'metrics':
      return (
        <MetricsCards
          workflowCount={props.workflowCount}
          advancedWorkflowCount={props.advancedWorkflowCount}
        />
      );
    case 'activity':
      return <ActivityTimeline />;
    case 'success-rate':
      return <SuccessRateChart />;
    case 'spending':
      return <SpendingChart />;
    case 'smart-recommendations':
      return <SmartWidget />;
    case 'anomaly-alerts':
      return <AnomalyAlertPanel />;
    case 'cost-breakdown':
      return <CostBreakdownChart />;
    default:
      return <div>Unknown widget type: {type}</div>;
  }
}
