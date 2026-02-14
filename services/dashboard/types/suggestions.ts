import type { Node, Edge } from '@xyflow/react';
import type { SecurityScore } from './security';

export type SuggestionType = 'optimization' | 'warning' | 'quality' | 'security';
export type { SecuritySeverity, SecurityScore } from './security';
export type SuggestionImpact = 'high' | 'medium' | 'low';

export interface Suggestion {
  id: string;
  type: SuggestionType;
  title: string;
  description: string;
  impact?: SuggestionImpact;
  estimatedSpeedup?: string;
  mitigation?: string;
  nodeIds?: string[];
}

export interface AnalysisResult {
  suggestions: Suggestion[];
  workflowScore: number; // 0-100
  securityScore?: SecurityScore; // Security score breakdown
}

export interface AnalysisConfig {
  useAI?: boolean;
  checkParallelization?: boolean;
  checkWarnings?: boolean;
  checkQuality?: boolean;
}

export interface WorkflowGraph {
  nodes: Node[];
  edges: Edge[];
}

export interface SuggestionRule {
  name: string;
  check: (graph: WorkflowGraph) => Suggestion[];
  priority: number;
}
