import { NextResponse } from 'next/server';
import { getExecutionStore } from '@/lib/execution/execution-store';

export async function GET() {
  try {
    const store = getExecutionStore();
    const summary = store.getSummary();

    return NextResponse.json({ summary });
  } catch (error) {
    console.error('[Executions] Failed to get summary:', error);
    return NextResponse.json(
      { error: 'Failed to get summary' },
      { status: 500 }
    );
  }
}
