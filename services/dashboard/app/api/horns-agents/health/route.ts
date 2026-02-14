/**
 * Next.js API Route: /api/horns-agents/health
 * Proxies requests to agents-api /api/v1/health
 */

import { NextResponse } from 'next/server'
import { getAgentsAPIClient } from '@/lib/agents-api'

export const dynamic = 'force-dynamic'

export async function GET() {
  try {
    const client = getAgentsAPIClient()
    const health = await client.getHealth()

    return NextResponse.json(health)
  } catch (error: any) {
    console.error('Error fetching health:', error)

    return NextResponse.json(
      { error: error.message || 'Failed to fetch health status' },
      { status: error.statusCode || 500 }
    )
  }
}
