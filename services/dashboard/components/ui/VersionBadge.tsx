'use client';

/**
 * Version badge component - displays current app version
 */

import { Tag } from 'lucide-react';
import packageJson from '@/package.json';

export function VersionBadge() {
  return (
    <span className="inline-flex items-center gap-2 px-3 py-1.5 bg-slate-800/50 border border-white/[0.06] rounded-lg text-xs text-slate-400">
      <Tag className="h-3 w-3" />
      <span>v{packageJson.version}</span>
    </span>
  );
}
