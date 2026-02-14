'use client';

import { useEffect, useMemo } from 'react';
import {
  ComposedChart,
  Bar,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { useExecutionStore } from '@/stores/executionStore';

export function SuccessRateChart() {
  const { successRates, fetchSuccessRates, isLoading } = useExecutionStore();

  useEffect(() => {
    fetchSuccessRates(30);
  }, [fetchSuccessRates]);

  const chartData = useMemo(() => {
    if (successRates.length === 0) {
      return [];
    }

    // Format data for chart (show last 14 days for readability)
    return successRates.slice(-14).map((day) => {
      const date = new Date(day.period);
      const label = date.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
      });

      return {
        day: label,
        total: day.total,
        rate: day.rate,
      };
    });
  }, [successRates]);

  const avgRate = useMemo(() => {
    if (chartData.length === 0) return 0;
    const sum = chartData.reduce((acc, day) => acc + day.rate, 0);
    return sum / chartData.length;
  }, [chartData]);

  if (isLoading && chartData.length === 0) {
    return (
      <div className="bg-slate-800/50 backdrop-blur border border-white/[0.06] rounded-xl p-4">
        <h3 className="text-base font-medium text-white mb-4">Success Rate Trend</h3>
        <div className="flex items-center justify-center h-[200px]">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-slate-800/50 backdrop-blur border border-white/[0.06] rounded-xl p-4">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-base font-medium text-white">Success Rate Trend</h3>
          <p className="text-sm text-slate-400">14-day execution success rate</p>
        </div>
        <div className="text-right">
          <div className="text-xs text-slate-400">Average</div>
          <div className="text-base font-medium text-green-400">
            {avgRate.toFixed(1)}%
          </div>
        </div>
      </div>

      {chartData.length === 0 ? (
        <div className="flex items-center justify-center h-[200px]">
          <div className="text-center text-slate-400 text-sm">
            <p>No execution data available</p>
            <p className="text-xs text-slate-500 mt-1">
              Run workflows to see success rate trends
            </p>
          </div>
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <ComposedChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis
              dataKey="day"
              stroke="#94a3b8"
              fontSize={12}
              tickLine={false}
            />
            <YAxis
              yAxisId="left"
              stroke="#94a3b8"
              fontSize={12}
              tickLine={false}
              label={{
                value: 'Executions',
                angle: -90,
                position: 'insideLeft',
                style: { fill: '#94a3b8', fontSize: 10 },
              }}
            />
            <YAxis
              yAxisId="right"
              orientation="right"
              stroke="#94a3b8"
              fontSize={12}
              tickLine={false}
              domain={[0, 100]}
              tickFormatter={(value) => `${value}%`}
              label={{
                value: 'Success %',
                angle: 90,
                position: 'insideRight',
                style: { fill: '#94a3b8', fontSize: 10 },
              }}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#1e293b',
                border: '1px solid #475569',
                borderRadius: '8px',
                color: '#fff',
              }}
              formatter={(value: number | undefined, name: string | undefined) => {
                if (value === undefined) return ['0', 'Unknown'];
                if (name === 'total') {
                  return [value, 'Total Executions'];
                }
                return [`${value.toFixed(1)}%`, 'Success Rate'];
              }}
            />
            <Legend
              wrapperStyle={{ fontSize: '12px', color: '#94a3b8' }}
              formatter={(value) =>
                value === 'total' ? 'Total Executions' : 'Success Rate'
              }
            />
            <Bar
              yAxisId="left"
              dataKey="total"
              fill="#3b82f6"
              radius={[4, 4, 0, 0]}
            />
            <Line
              yAxisId="right"
              type="monotone"
              dataKey="rate"
              stroke="#10b981"
              strokeWidth={2}
              dot={{ fill: '#10b981', r: 3 }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
