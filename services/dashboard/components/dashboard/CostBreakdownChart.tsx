'use client';

import { useMemo } from 'react';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from 'recharts';
import { useRouterStore } from '@/stores/routerStore';

const COLORS = [
  '#3b82f6', // blue
  '#10b981', // green
  '#f59e0b', // amber
  '#8b5cf6', // violet
  '#ec4899', // pink
  '#06b6d4', // cyan
];

export function CostBreakdownChart() {
  const { usageHistory } = useRouterStore();

  const chartData = useMemo(() => {
    // Aggregate cost by model
    const costByModel: Record<string, number> = {};

    usageHistory.forEach((record) => {
      const model = record.model || 'Unknown';
      costByModel[model] = (costByModel[model] || 0) + record.cost;
    });

    // Convert to chart data format
    const data = Object.entries(costByModel)
      .map(([model, cost]) => ({
        name: model,
        value: cost,
      }))
      .sort((a, b) => b.value - a.value); // Sort by cost descending

    return data;
  }, [usageHistory]);

  const totalCost = chartData.reduce((sum, item) => sum + item.value, 0);

  if (chartData.length === 0) {
    return (
      <div className="bg-slate-800/50 backdrop-blur border border-white/[0.06] rounded-xl p-4">
        <div>
          <h3 className="text-base font-medium text-white mb-4">Cost Breakdown by Model</h3>
        </div>
        <div className="flex items-center justify-center h-[200px]">
          <div className="text-center text-slate-400 text-sm">
            <p>No cost data available</p>
            <p className="text-xs text-slate-500 mt-1">
              Run workflows to see cost distribution
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-slate-800/50 backdrop-blur border border-white/[0.06] rounded-xl p-4">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-base font-medium text-white">Cost Breakdown by Model</h3>
          <p className="text-sm text-slate-400">Total spending distribution</p>
        </div>
        <div className="text-right">
          <div className="text-xs text-slate-400">Total</div>
          <div className="text-base font-medium text-blue-400">
            ${totalCost.toFixed(2)}
          </div>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={200}>
        <PieChart>
          <Pie
            data={chartData}
            cx="50%"
            cy="50%"
            labelLine={false}
            outerRadius={80}
            fill="#8884d8"
            dataKey="value"
          >
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              backgroundColor: '#1e293b',
              border: '1px solid #475569',
              borderRadius: '8px',
              color: '#fff',
            }}
            formatter={(value: number | undefined) =>
              value !== undefined ? `$${value.toFixed(4)}` : '$0.0000'
            }
          />
          <Legend
            wrapperStyle={{ fontSize: '12px', color: '#94a3b8' }}
            formatter={(value, entry: any) => {
              const percentage = ((entry.payload.value / totalCost) * 100).toFixed(1);
              return `${value} (${percentage}%)`;
            }}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
