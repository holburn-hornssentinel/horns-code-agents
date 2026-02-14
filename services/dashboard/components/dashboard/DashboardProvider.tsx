'use client';

import { useDashboardEvents } from '@/lib/hooks/useDashboardEvents';

interface DashboardProviderProps {
  children: React.ReactNode;
}

export function DashboardProvider({ children }: DashboardProviderProps) {
  // Hook automatically manages SSE connection lifecycle
  useDashboardEvents();

  return <>{children}</>;
}
