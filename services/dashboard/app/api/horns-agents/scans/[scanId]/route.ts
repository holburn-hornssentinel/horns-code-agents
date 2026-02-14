/**
 * Next.js API Route: /api/horns-agents/scans/[scanId]
 * Proxies requests to agents-api /api/v1/scans/{scan_id}
 */

import { NextRequest, NextResponse } from 'next/server'
import { getAgentsAPIClient } from '@/lib/agents-api'

export const dynamic = 'force-dynamic'

interface RouteParams {
  params: Promise<{ scanId: string }>
}

export async function GET(
  request: NextRequest,
  { params }: RouteParams
) {
  try {
    const { scanId } = await params
    const client = getAgentsAPIClient()

    const result = await client.getScanStatus(scanId)

    return NextResponse.json(result)
  } catch (error: any) {
    console.error('Error fetching scan status:', error)

    return NextResponse.json(
      { error: error.message || 'Failed to fetch scan status' },
      { status: error.statusCode || 500 }
    )
  }
}
