import { NextRequest, NextResponse } from 'next/server';
import { getExecutionStore } from '@/lib/execution/execution-store';

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;
    const store = getExecutionStore();
    const execution = store.getExecution(id);

    if (!execution) {
      return NextResponse.json(
        { error: 'Execution not found' },
        { status: 404 }
      );
    }

    return NextResponse.json({ execution });
  } catch (error) {
    console.error('[Executions] Failed to get execution:', error);
    return NextResponse.json(
      { error: 'Failed to get execution' },
      { status: 500 }
    );
  }
}

export async function PATCH(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;
    const body = await request.json();
    const { status, results, error: errorMessage } = body;

    const store = getExecutionStore();
    let execution = null;

    if (status === 'completed' && results) {
      execution = store.completeExecution(id, results);
    } else if (status === 'failed' && errorMessage) {
      execution = store.failExecution(id, errorMessage);
    } else if (status === 'aborted') {
      execution = store.abortExecution(id);
    } else {
      return NextResponse.json(
        { error: 'Invalid status or missing required fields' },
        { status: 400 }
      );
    }

    if (!execution) {
      return NextResponse.json(
        { error: 'Execution not found' },
        { status: 404 }
      );
    }

    return NextResponse.json({ execution });
  } catch (error) {
    console.error('[Executions] Failed to update execution:', error);
    return NextResponse.json(
      { error: 'Failed to update execution' },
      { status: 500 }
    );
  }
}
