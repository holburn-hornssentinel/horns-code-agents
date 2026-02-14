/**
 * Next.js API Route: /api/horns-agents/agents
 * Proxies requests to agents-api /api/v1/agents
 */

import { NextRequest, NextResponse } from 'next/server'
import { getAgentsAPIClient } from '@/lib/agents-api'

export const dynamic = 'force-dynamic'

export async function GET(request: NextRequest) {
  try {
    const client = getAgentsAPIClient()
    const searchParams = request.nextUrl.searchParams

    const name = searchParams.get('name')
    const category = searchParams.get('category')

    let result

    if (name) {
      // Get specific agent
      const agent = await client.getAgent(name)
      result = { agents: [agent], total: 1 }
    } else if (category) {
      // Filter by category
      result = await client.getAgentsByCategory(category)
    } else {
      // List all agents
      result = await client.listAgents()
    }

    return NextResponse.json(result)
  } catch (error: any) {
    console.error('Error fetching agents:', error)

    return NextResponse.json(
      { error: error.message || 'Failed to fetch agents' },
      { status: error.statusCode || 500 }
    )
  }
}
