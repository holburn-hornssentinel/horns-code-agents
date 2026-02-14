import { NextRequest, NextResponse } from 'next/server';
import { getAnomalyDetector } from '@/lib/anomaly/detector';

export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;
    const detector = getAnomalyDetector();
    const alert = detector.acknowledgeAlert(id);

    if (!alert) {
      return NextResponse.json(
        { error: 'Alert not found' },
        { status: 404 }
      );
    }

    return NextResponse.json({ alert });
  } catch (error) {
    console.error('[Anomalies] Failed to acknowledge alert:', error);
    return NextResponse.json(
      { error: 'Failed to acknowledge alert' },
      { status: 500 }
    );
  }
}
