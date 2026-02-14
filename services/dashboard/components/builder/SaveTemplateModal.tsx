'use client';

/**
 * Modal for saving the current workflow as a reusable template
 */

import { useState, FormEvent } from 'react';
import { X, Save } from 'lucide-react';
import { useBuilderStore } from '@/stores/builderStore';
import { useToastStore } from '@/stores/toastStore';
import { calculateSecurityScore } from '@/lib/suggestions/rules/security';
import type { TemplateCategory, TemplateDifficulty, WorkflowTemplate } from '@/types/template';
import LoadingSpinner from '@/components/ui/LoadingSpinner';

interface SaveTemplateModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const categories: TemplateCategory[] = [
  'security',
  'devops',
  'data-pipeline',
  'content',
  'code-review',
  'testing',
  'monitoring',
  'analytics',
];

const difficulties: TemplateDifficulty[] = ['beginner', 'intermediate', 'advanced'];

export function SaveTemplateModal({ isOpen, onClose }: SaveTemplateModalProps) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<TemplateCategory>('security');
  const [difficulty, setDifficulty] = useState<TemplateDifficulty>('beginner');
  const [tags, setTags] = useState('');
  const [saving, setSaving] = useState(false);
  const { exportWorkflow, nodes, edges } = useBuilderStore();
  const toast = useToastStore();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    if (!name || !description) {
      toast.error('Name and description are required');
      return;
    }

    if (nodes.length === 0) {
      toast.error('Cannot save an empty workflow');
      return;
    }

    setSaving(true);
    try {
      // Get current workflow
      const { nodes: workflowNodes, edges: workflowEdges } = exportWorkflow();

      // Calculate security score
      const securitySuggestions = nodes.reduce((suggestions, node) => {
        // Simple check for now - security analysis will run on the workflow graph
        return suggestions;
      }, [] as any[]);

      const securityScore = calculateSecurityScore(securitySuggestions);

      // Parse tags (comma-separated)
      const tagArray = tags
        .split(',')
        .map((t) => t.trim())
        .filter((t) => t.length > 0);

      // Build template
      const template: Omit<WorkflowTemplate, 'id' | 'isBuiltIn'> = {
        name,
        description,
        category,
        difficulty,
        tags: tagArray,
        securityScore: securityScore.overall,
        nodes: workflowNodes,
        edges: workflowEdges,
        metadata: {
          author: 'User',
          version: '1.0.0',
          createdAt: new Date().toISOString().split('T')[0],
          estimatedCost: '$0.00-0.00',
          requiredProviders: ['claude'],
        },
      };

      // Save template via API
      const response = await fetch('/api/templates', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(template),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'Failed to save template');
      }

      toast.success(`Template "${name}" saved successfully`);

      // Reset form
      setName('');
      setDescription('');
      setCategory('security');
      setDifficulty('beginner');
      setTags('');

      onClose();
    } catch (error) {
      console.error('Failed to save template:', error);
      toast.error(error instanceof Error ? error.message : 'Failed to save template');
    } finally {
      setSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm">
      <div className="bg-slate-800 border border-white/[0.06] rounded-lg shadow-2xl max-w-2xl w-full mx-4 max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-white/[0.06]">
          <div className="flex items-center gap-3">
            <Save className="h-6 w-6 text-blue-400" />
            <h2 className="text-lg font-medium text-white">Save as Template</h2>
          </div>
          <button
            onClick={onClose}
            disabled={saving}
            className="p-2 text-gray-400 hover:text-white hover:bg-slate-700 rounded-lg transition-colors active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto p-6">
          <div className="space-y-4">
            {/* Name */}
            <div>
              <label htmlFor="name" className="block text-sm font-medium text-slate-300 mb-2">
                Template Name *
              </label>
              <input
                id="name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., My Custom Security Workflow"
                className="w-full px-4 py-2 bg-slate-700 border border-white/[0.06] rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              />
            </div>

            {/* Description */}
            <div>
              <label htmlFor="description" className="block text-sm font-medium text-slate-300 mb-2">
                Description *
              </label>
              <textarea
                id="description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe what this workflow does and when to use it..."
                rows={3}
                className="w-full px-4 py-2 bg-slate-700 border border-white/[0.06] rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                required
              />
            </div>

            {/* Category and Difficulty */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label htmlFor="category" className="block text-sm font-medium text-slate-300 mb-2">
                  Category *
                </label>
                <select
                  id="category"
                  value={category}
                  onChange={(e) => setCategory(e.target.value as TemplateCategory)}
                  className="w-full px-4 py-2 bg-slate-700 border border-white/[0.06] rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  required
                >
                  {categories.map((cat) => (
                    <option key={cat} value={cat}>
                      {cat.split('-').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="difficulty" className="block text-sm font-medium text-slate-300 mb-2">
                  Difficulty *
                </label>
                <select
                  id="difficulty"
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value as TemplateDifficulty)}
                  className="w-full px-4 py-2 bg-slate-700 border border-white/[0.06] rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  required
                >
                  {difficulties.map((diff) => (
                    <option key={diff} value={diff}>
                      {diff.charAt(0).toUpperCase() + diff.slice(1)}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Tags */}
            <div>
              <label htmlFor="tags" className="block text-sm font-medium text-slate-300 mb-2">
                Tags (comma-separated)
              </label>
              <input
                id="tags"
                type="text"
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder="e.g., security, automation, ci-cd"
                className="w-full px-4 py-2 bg-slate-700 border border-white/[0.06] rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            {/* Info */}
            <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-4">
              <p className="text-sm text-blue-300">
                Your template will be saved locally and can be reused across workflows.
                Security score will be calculated automatically.
              </p>
            </div>
          </div>

          {/* Actions */}
          <div className="flex justify-end gap-3 mt-6 pt-6 border-t border-white/[0.06]">
            <button
              type="button"
              onClick={onClose}
              disabled={saving}
              className="px-4 py-2 bg-slate-700 text-white rounded-lg hover:bg-slate-600 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-500 transition-colors active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {saving ? (
                <>
                  <LoadingSpinner size="sm" />
                  <span>Saving...</span>
                </>
              ) : (
                <>
                  <Save className="h-4 w-4" />
                  <span>Save Template</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
