'use client';

import { useState, useEffect } from 'react';
import { getPreferences, getRecommendations } from '@/lib/personalization/preferences';
import { useRouterStore } from '@/stores/routerStore';
import { Lightbulb, TrendingDown, Shield, Zap } from 'lucide-react';

export default function SmartWidget() {
  const [recommendations, setRecommendations] = useState<string[]>([]);
  const [stats, setStats] = useState({ builder: 0, vibe: 0, qa: 0, workflows: 0 });
  const { budgetStatus, usageHistory } = useRouterStore();

  useEffect(() => {
    const prefs = getPreferences();
    const baseRecs = getRecommendations();

    // Add smart insights based on budget and usage
    const enhancedRecs = [...baseRecs];

    // Budget-based recommendations
    const budgetPct = (budgetStatus?.limit ?? 0) > 0 ? ((budgetStatus?.used ?? 0) / budgetStatus.limit) * 100 : 0;
    if (budgetPct > 80) {
      enhancedRecs.unshift('⚠️ Budget alert: Consider using Gemini Flash for cost-effective workflows (up to 70% savings)');
    } else if (budgetPct > 50) {
      enhancedRecs.push('💡 Optimize costs: Review your model selection in Router settings');
    }

    // Usage-based recommendations
    if (usageHistory.length > 10) {
      const recentModels = usageHistory.slice(-10).map(r => r.model);
      const claudeCount = recentModels.filter(m => m.includes('claude')).length;
      const geminiCount = recentModels.filter(m => m.includes('gemini')).length;

      if (claudeCount === 10 && geminiCount === 0) {
        enhancedRecs.push('🔄 Try Gemini models for variety - they excel at different tasks and can reduce costs');
      }
    }

    // Security reminder
    if (prefs.usageCount.workflows > 3) {
      enhancedRecs.push('🛡️ Security tip: Review template security scores to identify vulnerabilities early');
    }

    setRecommendations(enhancedRecs.slice(0, 4)); // Max 4 recommendations
    setStats(prefs.usageCount);
  }, [budgetStatus, usageHistory]);

  if (!recommendations.length) return null;

  return (
    <div className="bg-gradient-to-r from-purple-500/10 to-blue-500/10 border border-purple-500/30 rounded-xl p-6 mb-6">
      <div className="flex items-start gap-4">
        <div className="w-12 h-12 bg-purple-600 rounded-lg flex items-center justify-center flex-shrink-0">
          <Lightbulb className="h-6 w-6 text-white" />
        </div>
        <div className="flex-1">
          <h3 className="text-white font-semibold mb-2">Smart Recommendations</h3>
          <div className="space-y-2">
            {recommendations.map((rec, idx) => (
              <p key={idx} className="text-slate-300 text-sm">
                • {rec}
              </p>
            ))}
          </div>

          {/* Quick Stats */}
          <div className="grid grid-cols-4 gap-4 mt-4 pt-4 border-t border-purple-500/20">
            <div>
              <div className="text-lg font-medium text-purple-400">{stats.builder}</div>
              <div className="text-xs text-slate-400">Builder uses</div>
            </div>
            <div>
              <div className="text-lg font-medium text-blue-400">{stats.vibe}</div>
              <div className="text-xs text-slate-400">Vibe codes</div>
            </div>
            <div>
              <div className="text-lg font-medium text-green-400">{stats.workflows}</div>
              <div className="text-xs text-slate-400">Workflows</div>
            </div>
            <div>
              <div className="text-lg font-medium text-orange-400">{stats.qa}</div>
              <div className="text-xs text-slate-400">QA runs</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
