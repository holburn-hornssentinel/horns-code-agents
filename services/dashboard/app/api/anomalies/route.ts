import { NextRequest, NextResponse } from 'next/server';
import { getAnomalyDetector } from '@/lib/anomaly/detector';

export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const includeAcknowledged = searchParams.get('acknowledged') === 'true';

    const detector = getAnomalyDetector();
    const alerts = detector.getAlerts(includeAcknowledged);

    return NextResponse.json({ alerts });
  } catch (error) {
    console.error('[Anomalies] Failed to get alerts:', error);
    return NextResponse.json(
      { error: 'Failed to get alerts' },
      { status: 500 }
    );
  }
}
