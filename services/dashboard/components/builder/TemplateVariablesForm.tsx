'use client';

/**
 * Modal form for filling in template variables before import
 */

import { useState, FormEvent } from 'react';
import { X, FileCode } from 'lucide-react';
import { useBuilderStore } from '@/stores/builderStore';
import { useToastStore } from '@/stores/toastStore';
import { interpolateTemplate } from '@/lib/templates/interpolation';
import type { WorkflowTemplate, TemplateVariable } from '@/types/template';
import LoadingSpinner from '@/components/ui/LoadingSpinner';

interface TemplateVariablesFormProps {
  isOpen: boolean;
  onClose: () => void;
  template: WorkflowTemplate;
  variables: TemplateVariable[];
}

export function TemplateVariablesForm({
  isOpen,
  onClose,
  template,
  variables,
}: TemplateVariablesFormProps) {
  // Initialize values with defaults
  const [values, setValues] = useState<Record<string, string>>(() => {
    const initial: Record<string, string> = {};
    variables.forEach((v) => {
      initial[v.name] = v.defaultValue || '';
    });
    return initial;
  });

  const [importing, setImporting] = useState(false);
  const { importWorkflow } = useBuilderStore();
  const toast = useToastStore();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    // Validate required fields
    const missingRequired = variables.filter(
      (v) => v.required && (!values[v.name] || values[v.name].trim() === '')
    );

    if (missingRequired.length > 0) {
      toast.error(`Please fill in required fields: ${missingRequired.map((v) => v.name).join(', ')}`);
      return;
    }

    setImporting(true);
    try {
      // Interpolate template with values
      const interpolated = interpolateTemplate(template, values);

      // Import into builder
      importWorkflow(interpolated.nodes, interpolated.edges);

      toast.success(`Template "${template.name}" loaded with custom values`);
      onClose();
    } catch (error) {
      console.error('Failed to import template:', error);
      toast.error('Failed to import template');
    } finally {
      setImporting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm">
      <div className="bg-slate-800 border border-white/[0.06] rounded-lg shadow-2xl max-w-2xl w-full mx-4 max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-white/[0.06]">
          <div className="flex items-center gap-3">
            <FileCode className="h-6 w-6 text-blue-400" />
            <h2 className="text-lg font-medium text-white">Configure Template Variables</h2>
          </div>
          <button
            onClick={onClose}
            disabled={importing}
            className="p-2 text-gray-400 hover:text-white hover:bg-slate-700 rounded-lg transition-colors active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Info */}
        <div className="px-6 pt-4">
          <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-4">
            <p className="text-sm text-blue-300">
              This template uses variables. Fill in the values below to customize the workflow.
            </p>
          </div>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto p-6">
          <div className="space-y-4">
            {variables.map((variable) => (
              <div key={variable.name}>
                <label htmlFor={variable.name} className="block text-sm font-medium text-slate-300 mb-2">
                  {variable.name}
                  {variable.required && <span className="text-red-400 ml-1">*</span>}
                </label>
                {variable.description && (
                  <p className="text-xs text-slate-400 mb-2">{variable.description}</p>
                )}
                <input
                  id={variable.name}
                  type="text"
                  value={values[variable.name]}
                  onChange={(e) => setValues({ ...values, [variable.name]: e.target.value })}
                  placeholder={variable.defaultValue || `Enter ${variable.name}...`}
                  className="w-full px-4 py-2 bg-slate-700 border border-white/[0.06] rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  required={variable.required}
                />
              </div>
            ))}
          </div>

          {/* Actions */}
          <div className="flex justify-end gap-3 mt-6 pt-6 border-t border-white/[0.06]">
            <button
              type="button"
              onClick={onClose}
              disabled={importing}
              className="px-4 py-2 bg-slate-700 text-white rounded-lg hover:bg-slate-600 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={importing}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-500 transition-colors active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {importing ? (
                <>
                  <LoadingSpinner size="sm" />
                  <span>Importing...</span>
                </>
              ) : (
                <span>Apply & Import</span>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
