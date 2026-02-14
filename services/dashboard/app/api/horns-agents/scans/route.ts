/**
 * Next.js API Route: /api/horns-agents/scans
 * Proxies requests to agents-api /api/v1/scans
 */

import { NextRequest, NextResponse } from 'next/server'
import { getAgentsAPIClient } from '@/lib/agents-api'

export const dynamic = 'force-dynamic'

export async function POST(request: NextRequest) {
  try {
    const client = getAgentsAPIClient()
    const body = await request.json()

    const result = await client.createScan(body)

    return NextResponse.json(result)
  } catch (error: any) {
    console.error('Error creating scan:', error)

    return NextResponse.json(
      { error: error.message || 'Failed to create scan' },
      { status: error.statusCode || 500 }
    )
  }
}
