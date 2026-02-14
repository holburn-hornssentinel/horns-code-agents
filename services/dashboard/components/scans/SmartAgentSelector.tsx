/**
 * Smart Agent Selector
 * Suggests testing agents based on git changes
 */

'use client';

import { useState } from 'react';
import { Shield, Sparkles, GitBranch, AlertCircle } from 'lucide-react';
import { analyzeGitDiff, parseGitDiff, type AgentRecommendation } from '@/lib/smart-selection/git-analyzer';

interface SmartAgentSelectorProps {
  onAgentsSelected: (agents: string[]) => void;
  selectedAgents?: string[];
}

export default function SmartAgentSelector({
  onAgentsSelected,
  selectedAgents = [],
}: SmartAgentSelectorProps) {
  const [gitDiff, setGitDiff] = useState('');
  const [recommendations, setRecommendations] = useState<AgentRecommendation[]>([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const handleAnalyze = () => {
    setIsAnalyzing(true);

    try {
      const changes = parseGitDiff(gitDiff);
      const recs = analyzeGitDiff(changes);
      setRecommendations(recs);
    } catch (error) {
      console.error('Failed to analyze git diff:', error);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleApplyRecommendations = () => {
    const recommendedAgents = recommendations
      .filter(r => r.priority === 'high' || r.confidence > 0.7)
      .map(r => r.agent);

    onAgentsSelected(recommendedAgents);
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'high': return 'text-red-400 bg-red-500/10 border-red-500/30';
      case 'medium': return 'text-yellow-400 bg-yellow-500/10 border-yellow-500/30';
      case 'low': return 'text-blue-400 bg-blue-500/10 border-blue-500/30';
      default: return 'text-slate-400 bg-slate-500/10 border-slate-500/30';
    }
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center gap-2 text-white">
        <Sparkles className="h-5 w-5 text-blue-400" />
        <h3 className="font-medium">Smart Agent Selection</h3>
      </div>

      {/* Git Diff Input */}
      <div>
        <label className="block text-sm text-slate-400 mb-2">
          Paste git diff output
        </label>
        <textarea
          value={gitDiff}
          onChange={(e) => setGitDiff(e.target.value)}
          placeholder="git diff main...feature-branch"
          rows={6}
          className="w-full bg-slate-800 text-white px-3 py-2 rounded-lg border border-slate-600 focus:outline-none focus:border-blue-500 font-mono text-xs resize-none"
        />
      </div>

      {/* Analyze Button */}
      <button
        onClick={handleAnalyze}
        disabled={!gitDiff || isAnalyzing}
        className="w-full flex items-center justify-center gap-2 bg-blue-500 hover:bg-blue-600 disabled:bg-slate-700 disabled:text-slate-500 text-white font-medium py-2 rounded-lg transition-colors"
      >
        <GitBranch className="h-4 w-4" />
        {isAnalyzing ? 'Analyzing...' : 'Analyze Changes'}
      </button>

      {/* Recommendations */}
      {recommendations.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              {recommendations.length} agents recommended
            </p>
            <button
              onClick={handleApplyRecommendations}
              className="text-sm text-blue-400 hover:text-blue-300"
            >
              Apply High Priority
            </button>
          </div>

          <div className="space-y-2 max-h-64 overflow-y-auto">
            {recommendations.map((rec) => (
              <div
                key={rec.agent}
                className="bg-slate-800/50 border border-slate-700 rounded-lg p-3"
              >
                <div className="flex items-start gap-3">
                  <Shield className="h-5 w-5 text-blue-400 flex-shrink-0 mt-0.5" />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-sm font-medium text-white">
                        {rec.agent}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded text-xs font-medium border ${getPriorityColor(rec.priority)}`}
                      >
                        {rec.priority}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400">{rec.reason}</p>
                    <div className="mt-2 flex items-center gap-2">
                      <div className="flex-1 bg-slate-700 rounded-full h-1.5">
                        <div
                          className="bg-blue-500 h-1.5 rounded-full transition-all"
                          style={{ width: `${rec.confidence * 100}%` }}
                        />
                      </div>
                      <span className="text-xs text-slate-500">
                        {Math.round(rec.confidence * 100)}%
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Help Text */}
      <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-3">
        <div className="flex gap-2">
          <AlertCircle className="h-4 w-4 text-blue-400 flex-shrink-0 mt-0.5" />
          <div className="text-xs text-blue-300">
            <p className="font-medium mb-1">How it works:</p>
            <ul className="space-y-1 text-blue-300/80">
              <li>• Run: <code className="bg-blue-500/20 px-1 rounded">git diff main...your-branch</code></li>
              <li>• Paste the output above</li>
              <li>• Get AI-recommended testing agents based on your changes</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
