/**
 * Next.js API Route: /api/horns-agents/scans/[scanId]/cancel
 * Proxies requests to agents-api /api/v1/scans/{scan_id}/cancel
 */

import { NextRequest, NextResponse } from 'next/server'
import { getAgentsAPIClient } from '@/lib/agents-api'

export const dynamic = 'force-dynamic'

interface RouteParams {
  params: Promise<{ scanId: string }>
}

export async function POST(
  request: NextRequest,
  { params }: RouteParams
) {
  try {
    const { scanId } = await params
    const client = getAgentsAPIClient()

    const result = await client.cancelScan(scanId)

    return NextResponse.json(result)
  } catch (error: any) {
    console.error('Error cancelling scan:', error)

    return NextResponse.json(
      { error: error.message || 'Failed to cancel scan' },
      { status: error.statusCode || 500 }
    )
  }
}
