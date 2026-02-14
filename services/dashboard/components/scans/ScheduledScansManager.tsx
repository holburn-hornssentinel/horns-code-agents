/**
 * Scheduled Scans Manager
 * UI for creating and managing scheduled scans
 */

'use client';

import { useState, useEffect } from 'react';
import { Clock, Play, Pause, Trash2, Plus, Calendar } from 'lucide-react';
import {
  getScheduledScans,
  saveScheduledScan,
  deleteScheduledScan,
  toggleScheduledScan,
  formatFrequency,
  type ScheduledScan,
  type ScheduleFrequency,
} from '@/lib/scheduling/scheduler';

export default function ScheduledScansManager() {
  const [scans, setScans] = useState<ScheduledScan[]>([]);
  const [showCreateForm, setShowCreateForm] = useState(false);

  // Form state
  const [name, setName] = useState('');
  const [targetUrl, setTargetUrl] = useState('');
  const [frequency, setFrequency] = useState<ScheduleFrequency>('daily');
  const [notifyEmail, setNotifyEmail] = useState('');

  useEffect(() => {
    loadScans();
  }, []);

  const loadScans = () => {
    setScans(getScheduledScans());
  };

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();

    saveScheduledScan({
      name,
      targetUrl,
      agents: ['security', 'accessibility', 'performance'], // Default agents
      outputFormat: 'html',
      frequency,
      enabled: true,
      notifyEmail: notifyEmail || undefined,
    });

    // Reset form
    setName('');
    setTargetUrl('');
    setFrequency('daily');
    setNotifyEmail('');
    setShowCreateForm(false);

    loadScans();
  };

  const handleToggle = (id: string) => {
    toggleScheduledScan(id);
    loadScans();
  };

  const handleDelete = (id: string) => {
    if (confirm('Are you sure you want to delete this scheduled scan?')) {
      deleteScheduledScan(id);
      loadScans();
    }
  };

  const formatNextRun = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = date.getTime() - now.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffHours / 24);

    if (diffMs < 0) {
      return 'Overdue';
    } else if (diffHours < 1) {
      return 'In < 1 hour';
    } else if (diffHours < 24) {
      return `In ${diffHours} hours`;
    } else {
      return `In ${diffDays} days`;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Clock className="h-6 w-6 text-blue-400" />
          <h2 className="text-xl font-semibold text-white">Scheduled Scans</h2>
        </div>
        <button
          onClick={() => setShowCreateForm(!showCreateForm)}
          className="flex items-center gap-2 bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-lg transition-colors"
        >
          <Plus className="h-4 w-4" />
          New Schedule
        </button>
      </div>

      {/* Create Form */}
      {showCreateForm && (
        <form onSubmit={handleCreate} className="bg-slate-800 border border-slate-700 rounded-lg p-6 space-y-4">
          <h3 className="text-lg font-medium text-white mb-4">Create Scheduled Scan</h3>

          <div>
            <label className="block text-sm text-slate-400 mb-2">Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., Production Security Check"
              required
              className="w-full bg-slate-900 text-white px-3 py-2 rounded border border-slate-600 focus:outline-none focus:border-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm text-slate-400 mb-2">Target URL</label>
            <input
              type="url"
              value={targetUrl}
              onChange={(e) => setTargetUrl(e.target.value)}
              placeholder="https://example.com"
              required
              className="w-full bg-slate-900 text-white px-3 py-2 rounded border border-slate-600 focus:outline-none focus:border-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm text-slate-400 mb-2">Frequency</label>
            <select
              value={frequency}
              onChange={(e) => setFrequency(e.target.value as ScheduleFrequency)}
              className="w-full bg-slate-900 text-white px-3 py-2 rounded border border-slate-600 focus:outline-none focus:border-blue-500"
            >
              <option value="hourly">Hourly</option>
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </div>

          <div>
            <label className="block text-sm text-slate-400 mb-2">Notification Email (optional)</label>
            <input
              type="email"
              value={notifyEmail}
              onChange={(e) => setNotifyEmail(e.target.value)}
              placeholder="your@email.com"
              className="w-full bg-slate-900 text-white px-3 py-2 rounded border border-slate-600 focus:outline-none focus:border-blue-500"
            />
          </div>

          <div className="flex gap-2">
            <button
              type="submit"
              className="flex-1 bg-blue-500 hover:bg-blue-600 text-white font-medium py-2 rounded transition-colors"
            >
              Create Schedule
            </button>
            <button
              type="button"
              onClick={() => setShowCreateForm(false)}
              className="px-4 bg-slate-700 hover:bg-slate-600 text-white rounded transition-colors"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Scheduled Scans List */}
      {scans.length === 0 ? (
        <div className="bg-slate-800 border border-slate-700 rounded-lg p-8 text-center">
          <Calendar className="h-12 w-12 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-400">No scheduled scans yet</p>
          <p className="text-sm text-slate-500 mt-1">Create one to automate your security testing</p>
        </div>
      ) : (
        <div className="space-y-3">
          {scans.map((scan) => (
            <div
              key={scan.id}
              className={`bg-slate-800 border rounded-lg p-4 transition-all ${
                scan.enabled ? 'border-slate-700' : 'border-slate-800 opacity-60'
              }`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className="text-white font-medium">{scan.name}</h3>
                    <span
                      className={`px-2 py-0.5 rounded text-xs font-medium ${
                        scan.enabled
                          ? 'bg-green-500/20 text-green-400'
                          : 'bg-slate-600/20 text-slate-400'
                      }`}
                    >
                      {scan.enabled ? 'Active' : 'Paused'}
                    </span>
                  </div>

                  <p className="text-sm text-slate-400 mb-3">{scan.targetUrl}</p>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <p className="text-slate-500 text-xs mb-1">Frequency</p>
                      <p className="text-slate-300">{formatFrequency(scan.frequency)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500 text-xs mb-1">Next Run</p>
                      <p className="text-slate-300">{formatNextRun(scan.nextRun)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500 text-xs mb-1">Agents</p>
                      <p className="text-slate-300">{scan.agents.length} selected</p>
                    </div>
                    {scan.lastRun && (
                      <div>
                        <p className="text-slate-500 text-xs mb-1">Last Run</p>
                        <p className="text-slate-300">
                          {new Date(scan.lastRun).toLocaleDateString()}
                        </p>
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex gap-2 ml-4">
                  <button
                    onClick={() => handleToggle(scan.id)}
                    className={`p-2 rounded transition-colors ${
                      scan.enabled
                        ? 'bg-yellow-500/20 text-yellow-400 hover:bg-yellow-500/30'
                        : 'bg-green-500/20 text-green-400 hover:bg-green-500/30'
                    }`}
                    title={scan.enabled ? 'Pause' : 'Resume'}
                  >
                    {scan.enabled ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                  </button>
                  <button
                    onClick={() => handleDelete(scan.id)}
                    className="p-2 bg-red-500/20 text-red-400 hover:bg-red-500/30 rounded transition-colors"
                    title="Delete"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
