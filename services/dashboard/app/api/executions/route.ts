import { NextRequest, NextResponse } from 'next/server';
import { getExecutionStore } from '@/lib/execution/execution-store';
import type { ExecutionStatus } from '@/types/execution';

export async function GET(request: NextRequest) {
  try {
    const store = getExecutionStore();
    const { searchParams } = new URL(request.url);

    const limit = parseInt(searchParams.get('limit') || '50');
    const offset = parseInt(searchParams.get('offset') || '0');
    const status = searchParams.get('status') as ExecutionStatus | undefined;
    const since = searchParams.get('since')
      ? parseInt(searchParams.get('since')!)
      : undefined;

    const executions = store.getRecords({
      limit,
      offset,
      status,
      since,
    });

    return NextResponse.json({ executions, count: executions.length });
  } catch (error) {
    console.error('[Executions] Failed to get executions:', error);
    return NextResponse.json(
      { error: 'Failed to get executions' },
      { status: 500 }
    );
  }
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { workflowName, workflowSlug, model, stepCount, triggerType } = body;

    if (!workflowName || !workflowSlug || !model || stepCount === undefined) {
      return NextResponse.json(
        { error: 'Missing required fields: workflowName, workflowSlug, model, stepCount' },
        { status: 400 }
      );
    }

    const store = getExecutionStore();
    const execution = store.startExecution({
      workflowName,
      workflowSlug,
      model,
      stepCount,
      triggerType,
    });

    return NextResponse.json({ execution }, { status: 201 });
  } catch (error) {
    console.error('[Executions] Failed to create execution:', error);
    return NextResponse.json(
      { error: 'Failed to create execution' },
      { status: 500 }
    );
  }
}
