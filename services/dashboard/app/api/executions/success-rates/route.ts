import { NextRequest, NextResponse } from 'next/server';
import { getExecutionStore } from '@/lib/execution/execution-store';

export async function GET(request: NextRequest) {
  try {
    const store = getExecutionStore();
    const { searchParams } = new URL(request.url);

    const days = parseInt(searchParams.get('days') || '30');
    const successRates = store.getSuccessRates(days);

    return NextResponse.json({ successRates });
  } catch (error) {
    console.error('[Executions] Failed to get success rates:', error);
    return NextResponse.json(
      { error: 'Failed to get success rates' },
      { status: 500 }
    );
  }
}
