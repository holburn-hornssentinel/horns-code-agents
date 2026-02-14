'use client';

/**
 * Template gallery for browsing and importing workflow templates
 */

import { useState, useEffect, useRef } from 'react';
import {
  X,
  Shield,
  GitBranch,
  Database,
  FileText,
  Code,
  Zap,
  TestTube2,
  Activity,
  BarChart3,
  Trash2,
  Download,
  Upload,
  Save,
} from 'lucide-react';
import { useBuilderStore } from '@/stores/builderStore';
import { useToastStore } from '@/stores/toastStore';
import { extractVariables } from '@/lib/templates/interpolation';
import { TemplateVariablesForm } from './TemplateVariablesForm';
import { SaveTemplateModal } from './SaveTemplateModal';
import type { TemplateMetadata, TemplateCategory, WorkflowTemplate } from '@/types/template';
import LoadingSpinner from '@/components/ui/LoadingSpinner';

interface TemplateGalleryProps {
  isOpen: boolean;
  onClose: () => void;
}

type FilterType = 'all' | 'built-in' | 'user';

const categoryIcons: Record<TemplateCategory, React.ComponentType<{ className?: string }>> = {
  security: Shield,
  devops: GitBranch,
  'data-pipeline': Database,
  content: FileText,
  'code-review': Code,
  testing: TestTube2,
  monitoring: Activity,
  analytics: BarChart3,
};

const categoryColors: Record<TemplateCategory, string> = {
  security: 'bg-red-500',
  devops: 'bg-blue-500',
  'data-pipeline': 'bg-green-500',
  content: 'bg-purple-500',
  'code-review': 'bg-yellow-500',
  testing: 'bg-cyan-500',
  monitoring: 'bg-orange-500',
  analytics: 'bg-pink-500',
};

const difficultyColors = {
  beginner: 'text-green-400 bg-green-500/20',
  intermediate: 'text-yellow-400 bg-yellow-500/20',
  advanced: 'text-red-400 bg-red-500/20',
};

export function TemplateGallery({ isOpen, onClose }: TemplateGalleryProps) {
  const [templates, setTemplates] = useState<TemplateMetadata[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState<TemplateCategory | 'all'>('all');
  const [filterType, setFilterType] = useState<FilterType>('all');
  const [importing, setImporting] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [variablesModalOpen, setVariablesModalOpen] = useState(false);
  const [saveModalOpen, setSaveModalOpen] = useState(false);
  const [templateWithVariables, setTemplateWithVariables] = useState<{
    template: WorkflowTemplate;
    variables: any[];
  } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const { importWorkflow } = useBuilderStore();
  const toast = useToastStore();

  useEffect(() => {
    if (isOpen) {
      loadTemplates();
    }
  }, [isOpen]);

  const loadTemplates = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/templates');
      if (!response.ok) throw new Error('Failed to load templates');

      const data = await response.json();
      setTemplates(data);
    } catch (error) {
      console.error('Failed to load templates:', error);
      toast.error('Failed to load templates');
    } finally {
      setLoading(false);
    }
  };

  const handleUseTemplate = async (templateId: string) => {
    setImporting(templateId);
    try {
      // Fetch full template with nodes and edges
      const response = await fetch(`/api/templates?id=${templateId}`);
      if (!response.ok) throw new Error('Failed to load template');

      const template: WorkflowTemplate = await response.json();

      // Check for variables
      const variables = extractVariables(template);

      if (variables.length > 0) {
        // Show variables form
        setTemplateWithVariables({ template, variables });
        setVariablesModalOpen(true);
        setImporting(null);
      } else {
        // Import directly
        importWorkflow(template.nodes, template.edges);
        toast.success(`Template "${template.name}" loaded successfully`);
        onClose();
      }
    } catch (error) {
      console.error('Failed to import template:', error);
      toast.error('Failed to import template');
      setImporting(null);
    }
  };

  const handleDeleteTemplate = async (templateId: string, e: React.MouseEvent) => {
    e.stopPropagation();

    if (!confirm('Are you sure you want to delete this template?')) {
      return;
    }

    setDeleting(templateId);
    try {
      const response = await fetch(`/api/templates?id=${templateId}`, {
        method: 'DELETE',
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'Failed to delete template');
      }

      toast.success('Template deleted successfully');
      loadTemplates(); // Reload templates
    } catch (error) {
      console.error('Failed to delete template:', error);
      toast.error(error instanceof Error ? error.message : 'Failed to delete template');
    } finally {
      setDeleting(null);
    }
  };

  const handleExportTemplate = async (templateId: string, e: React.MouseEvent) => {
    e.stopPropagation();

    try {
      const response = await fetch(`/api/templates?id=${templateId}`);
      if (!response.ok) throw new Error('Failed to load template');

      const template: WorkflowTemplate = await response.json();

      // Download as JSON
      const blob = new Blob([JSON.stringify(template, null, 2)], {
        type: 'application/json',
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `template-${templateId}.json`;
      a.click();
      URL.revokeObjectURL(url);

      toast.success('Template exported successfully');
    } catch (error) {
      console.error('Failed to export template:', error);
      toast.error('Failed to export template');
    }
  };

  const handleImportFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      const text = await file.text();
      const template: WorkflowTemplate = JSON.parse(text);

      // Validate required fields
      if (!template.name || !template.nodes || !template.edges || !template.category) {
        throw new Error('Invalid template file: missing required fields');
      }

      // Save template
      const response = await fetch('/api/templates', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(template),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'Failed to import template');
      }

      toast.success('Template imported successfully');
      loadTemplates();
    } catch (error) {
      console.error('Failed to import template file:', error);
      toast.error(error instanceof Error ? error.message : 'Failed to import template');
    } finally {
      // Reset file input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const filteredTemplates = templates.filter((t) => {
    // Filter by category
    if (selectedCategory !== 'all' && t.category !== selectedCategory) {
      return false;
    }

    // Filter by type
    if (filterType === 'built-in' && !t.isBuiltIn) {
      return false;
    }
    if (filterType === 'user' && t.isBuiltIn) {
      return false;
    }

    return true;
  });

  if (!isOpen) return null;

  return (
    <>
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm">
        <div className="bg-slate-800 border border-white/[0.06] rounded-lg shadow-2xl max-w-6xl w-full mx-4 max-h-[90vh] overflow-hidden flex flex-col">
          {/* Header */}
          <div className="flex items-center justify-between p-6 border-b border-white/[0.06]">
            <div className="flex items-center gap-3">
              <Zap className="h-6 w-6 text-blue-400" />
              <h2 className="text-lg font-medium text-white">Workflow Templates</h2>
            </div>
            <div className="flex items-center gap-2">
              {/* Save Current Button */}
              <button
                onClick={() => setSaveModalOpen(true)}
                className="flex items-center gap-2 px-3 py-2 bg-green-600 hover:bg-green-700 text-white text-sm font-medium rounded-lg transition-colors active:scale-[0.98]"
              >
                <Save className="h-4 w-4" />
                <span>Save Current</span>
              </button>

              {/* Import Button */}
              <button
                onClick={() => fileInputRef.current?.click()}
                className="flex items-center gap-2 px-3 py-2 bg-slate-700 hover:bg-slate-600 text-white text-sm font-medium rounded-lg transition-colors active:scale-[0.98]"
              >
                <Upload className="h-4 w-4" />
                <span>Import</span>
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept=".json"
                onChange={handleImportFile}
                className="hidden"
              />

              {/* Close Button */}
              <button
                onClick={onClose}
                className="p-2 text-gray-400 hover:text-white hover:bg-slate-700 rounded-lg transition-colors active:scale-[0.98]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
          </div>

          {/* Filter Tabs */}
          <div className="flex gap-2 p-4 border-b border-white/[0.06]">
            <button
              onClick={() => setFilterType('all')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                filterType === 'all'
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
              }`}
            >
              All
            </button>
            <button
              onClick={() => setFilterType('built-in')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                filterType === 'built-in'
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
              }`}
            >
              Built-in
            </button>
            <button
              onClick={() => setFilterType('user')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                filterType === 'user'
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
              }`}
            >
              My Templates
            </button>
          </div>

          {/* Category Filter */}
          <div className="flex gap-2 p-4 border-b border-white/[0.06] overflow-x-auto">
            <button
              onClick={() => setSelectedCategory('all')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
                selectedCategory === 'all'
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
              }`}
            >
              All Categories
            </button>
            {Object.entries(categoryIcons).map(([category, Icon]) => (
              <button
                key={category}
                onClick={() => setSelectedCategory(category as TemplateCategory)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
                  selectedCategory === category
                    ? 'bg-blue-600 text-white'
                    : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                }`}
              >
                <Icon className="h-4 w-4" />
                {category.split('-').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')}
              </button>
            ))}
          </div>

          {/* Content */}
          <div className="flex-1 overflow-y-auto p-6">
            {loading ? (
              <div className="flex items-center justify-center h-64">
                <LoadingSpinner size="lg" message="Loading templates..." />
              </div>
            ) : filteredTemplates.length === 0 ? (
              <div className="text-center py-12 text-slate-400">
                No templates found in this category.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {filteredTemplates.map((template) => {
                  const Icon = categoryIcons[template.category];
                  const categoryColor = categoryColors[template.category];

                  return (
                    <div
                      key={template.id}
                      className="bg-slate-800/50 border border-white/[0.06] rounded-lg p-4 hover:border-slate-600 transition-all hover:-translate-y-1 hover:shadow-lg hover:shadow-blue-500/10"
                    >
                      {/* Icon and Category */}
                      <div className="flex items-start justify-between mb-3">
                        <div className={`p-3 ${categoryColor} rounded-lg`}>
                          <Icon className="h-6 w-6 text-white" />
                        </div>
                        <div className="flex gap-2">
                          {/* Security Score */}
                          <div className="flex items-center gap-1 px-2 py-1 bg-slate-700 rounded text-xs">
                            <Shield className="h-3 w-3 text-green-400" />
                            <span className="text-white font-medium">{template.securityScore}</span>
                          </div>
                          {/* Difficulty */}
                          <div className={`px-2 py-1 rounded text-xs ${difficultyColors[template.difficulty]}`}>
                            {template.difficulty}
                          </div>
                        </div>
                      </div>

                      {/* Name and Description */}
                      <h3 className="text-white font-medium mb-2">{template.name}</h3>
                      <p className="text-slate-400 text-sm mb-4 line-clamp-2">
                        {template.description}
                      </p>

                      {/* Tags */}
                      <div className="flex flex-wrap gap-1 mb-4">
                        {template.tags.slice(0, 3).map((tag) => (
                          <span
                            key={tag}
                            className="px-2 py-1 bg-slate-700/50 text-slate-300 text-xs rounded"
                          >
                            {tag}
                          </span>
                        ))}
                        {template.tags.length > 3 && (
                          <span className="px-2 py-1 bg-slate-700/50 text-slate-300 text-xs rounded">
                            +{template.tags.length - 3}
                          </span>
                        )}
                      </div>

                      {/* Metadata */}
                      <div className="flex items-center justify-between text-xs text-slate-400 mb-4">
                        <span>Cost: {template.metadata.estimatedCost}</span>
                        <span>v{template.metadata.version}</span>
                      </div>

                      {/* Actions */}
                      <div className="flex gap-2">
                        <button
                          onClick={() => handleUseTemplate(template.id)}
                          disabled={importing === template.id}
                          className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-600 text-white text-sm font-medium rounded-lg transition-colors active:scale-[0.98]"
                        >
                          {importing === template.id ? 'Loading...' : 'Use Template'}
                        </button>

                        {/* Export Button */}
                        <button
                          onClick={(e) => handleExportTemplate(template.id, e)}
                          className="px-3 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg transition-colors active:scale-[0.98]"
                          title="Export template"
                        >
                          <Download className="h-4 w-4" />
                        </button>

                        {/* Delete Button (only for user templates) */}
                        {!template.isBuiltIn && (
                          <button
                            onClick={(e) => handleDeleteTemplate(template.id, e)}
                            disabled={deleting === template.id}
                            className="px-3 py-2 bg-red-600/20 hover:bg-red-600/30 text-red-400 rounded-lg transition-colors active:scale-[0.98] disabled:opacity-50"
                            title="Delete template"
                          >
                            {deleting === template.id ? (
                              <LoadingSpinner size="sm" />
                            ) : (
                              <Trash2 className="h-4 w-4" />
                            )}
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Variables Form Modal */}
      {templateWithVariables && (
        <TemplateVariablesForm
          isOpen={variablesModalOpen}
          onClose={() => {
            setVariablesModalOpen(false);
            setTemplateWithVariables(null);
            onClose(); // Close parent modal too
          }}
          template={templateWithVariables.template}
          variables={templateWithVariables.variables}
        />
      )}

      {/* Save Template Modal */}
      <SaveTemplateModal
        isOpen={saveModalOpen}
        onClose={() => {
          setSaveModalOpen(false);
          loadTemplates(); // Reload templates after saving
        }}
      />
    </>
  );
}
