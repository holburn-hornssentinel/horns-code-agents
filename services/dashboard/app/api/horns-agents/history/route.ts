/**
 * Next.js API Route: /api/horns-agents/history
 * Proxies requests to agents-api /api/v1/history
 */

import { NextRequest, NextResponse } from 'next/server'
import { getAgentsAPIClient } from '@/lib/agents-api'

export const dynamic = 'force-dynamic'

export async function GET(request: NextRequest) {
  try {
    const client = getAgentsAPIClient()
    const searchParams = request.nextUrl.searchParams

    const page = parseInt(searchParams.get('page') || '1')
    const pageSize = parseInt(searchParams.get('page_size') || '20')
    const targetUrl = searchParams.get('target_url') || undefined

    const result = await client.getHistory(page, pageSize, targetUrl)

    return NextResponse.json(result)
  } catch (error: any) {
    console.error('Error fetching history:', error)

    return NextResponse.json(
      { error: error.message || 'Failed to fetch history' },
      { status: error.statusCode || 500 }
    )
  }
}
