import { NextRequest, NextResponse } from 'next/server';
import { getAnomalyDetector } from '@/lib/anomaly/detector';

export async function GET() {
  try {
    const detector = getAnomalyDetector();
    const config = detector.getConfig();

    return NextResponse.json({ config });
  } catch (error) {
    console.error('[Anomalies] Failed to get config:', error);
    return NextResponse.json(
      { error: 'Failed to get config' },
      { status: 500 }
    );
  }
}

export async function PUT(request: NextRequest) {
  try {
    const body = await request.json();
    const detector = getAnomalyDetector();

    detector.updateConfig(body);
    const config = detector.getConfig();

    return NextResponse.json({ config });
  } catch (error) {
    console.error('[Anomalies] Failed to update config:', error);
    return NextResponse.json(
      { error: 'Failed to update config' },
      { status: 500 }
    );
  }
}
