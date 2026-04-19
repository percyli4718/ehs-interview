import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import {
  BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from 'recharts';
import ArchLayout from '../components/ArchLayout';

// ── API types ──────────────────────────────────────────────────────────────

interface RunMetrics {
  loss: number;
  accuracy: number;
}

interface RunParams {
  epochs?: number;
  lr?: number;
  batch_size?: number;
  model?: string;
  [key: string]: number | string | undefined;
}

interface Run {
  run_id: string;
  status: 'FINISHED' | 'FAILED' | 'RUNNING';
  metrics: RunMetrics;
  params: RunParams;
  start_time: string;
}

interface Experiment {
  name: string;
  description: string;
  runs: Run[];
}

interface MlflowResponse {
  experiments: Experiment[];
}

// ── Helpers ────────────────────────────────────────────────────────────────

const statusColor: Record<Run['status'], string> = {
  FINISHED: 'bg-green-100 text-green-700 border-green-300',
  FAILED: 'bg-red-100 text-red-700 border-red-300',
  RUNNING: 'bg-blue-100 text-blue-700 border-blue-300',
};

const statusLabel: Record<Run['status'], string> = {
  FINISHED: '完成',
  FAILED: '失败',
  RUNNING: '运行中',
};

const paramLabel: Record<string, string> = {
  epochs: '轮次',
  lr: '学习率',
  batch_size: '批次',
  model: '模型',
};

// ── Page ───────────────────────────────────────────────────────────────────

const ArchMlflow: React.FC = () => {
  const [data, setData] = useState<MlflowResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const [selectedRuns, setSelectedRuns] = useState<Set<string>>(new Set());

  const fetchData = useCallback(async () => {
    try {
      const res = await axios.get('/api/evals/mlflow-experiments');
      setData(res.data);
    } catch (err) {
      setError('加载 MLflow 实验数据失败：' + (err as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // ── Derived metrics ────────────────────────────────────────────────────

  const allRuns = data?.experiments.flatMap(e => e.runs) ?? [];
  const totalExperiments = data?.experiments.length ?? 0;
  const totalRuns = allRuns.length;
  const bestAccuracy = allRuns.length > 0
    ? Math.max(...allRuns.map(r => r.metrics.accuracy ?? 0))
    : 0;
  const bestLoss = allRuns.length > 0
    ? Math.min(...allRuns.filter(r => r.metrics.loss != null).map(r => r.metrics.loss))
    : 0;

  // Chart data: accuracy bar chart
  const accuracyChartData = allRuns.map(r => ({
    run: r.run_id.slice(0, 8),
    accuracy: r.metrics.accuracy ?? 0,
    status: r.status,
  }));

  // Chart data: loss line chart (grouped by experiment)
  const lossChartData = data?.experiments.flatMap(exp =>
    exp.runs
      .filter(r => r.metrics.loss != null)
      .sort((a, b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime())
      .map((r, i) => ({
        run: r.run_id.slice(0, 8),
        loss: r.metrics.loss,
        experiment: exp.name,
        index: i,
      }))
  ) ?? [];

  // ── Toggle helpers ─────────────────────────────────────────────────────

  const toggleExperiment = (idx: number) => {
    setExpanded(prev => {
      const next = new Set(prev);
      next.has(idx) ? next.delete(idx) : next.add(idx);
      return next;
    });
  };

  const toggleRun = (runId: string) => {
    setSelectedRuns(prev => {
      const next = new Set(prev);
      next.has(runId) ? next.delete(runId) : next.add(runId);
      return next;
    });
  };

  const allRunsSelected = (runs: Run[]) => runs.every(r => selectedRuns.has(r.run_id));
  const selectAllRuns = (runs: Run[]) => {
    setSelectedRuns(prev => {
      const next = new Set(prev);
      if (runs.every(r => next.has(r.run_id))) {
        runs.forEach(r => next.delete(r.run_id));
      } else {
        runs.forEach(r => next.add(r.run_id));
      }
      return next;
    });
  };

  // ── Loading / error states ─────────────────────────────────────────────

  if (loading) return (
    <div className="flex items-center justify-center py-20">
      <div className="text-center">
        <div className="animate-spin rounded-full h-10 w-10 border-4 border-blue-500 border-t-transparent mx-auto mb-3" />
        <p className="text-gray-500 text-sm">正在加载 MLflow 实验数据...</p>
      </div>
    </div>
  );

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">MLflow 实验追踪</h1>
        <p className="text-gray-500 text-sm mt-1">实验管理 · Run 对比 · 指标可视化</p>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg mb-6 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={fetchData} className="text-sm underline ml-4">重试</button>
        </div>
      )}

      {totalExperiments === 0 && !error && (
        <div className="bg-white rounded-xl shadow border border-gray-200 p-12 text-center">
          <div className="text-4xl mb-3">🧪</div>
          <h3 className="text-lg font-medium text-gray-700 mb-1">暂无实验数据</h3>
          <p className="text-gray-500 text-sm">当有 MLflow 实验运行后，数据将自动显示在此处</p>
        </div>
      )}

      {totalExperiments > 0 && (
        <>
          {/* Summary Cards */}
          <div className="grid grid-cols-4 gap-4 mb-6">
            <SummaryCard label="实验总数" value={totalExperiments.toString()} icon="📂" />
            <SummaryCard label="Run 总数" value={totalRuns.toString()} icon="🏃" />
            <SummaryCard label="最佳准确率" value={bestAccuracy.toFixed(4)} icon="🎯" />
            <SummaryCard label="最佳损失" value={bestLoss.toFixed(4)} icon="📉" />
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-2 gap-6 mb-6">
            {/* Accuracy Bar Chart */}
            <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
              <h3 className="text-sm font-medium text-gray-700 mb-3">准确率对比</h3>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={accuracyChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="run" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                  <Tooltip formatter={(v: unknown) => typeof v === 'number' ? v.toFixed(4) : String(v)} />
                  <Legend />
                  <Bar dataKey="accuracy" name="准确率" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Loss Line Chart */}
            <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
              <h3 className="text-sm font-medium text-gray-700 mb-3">损失趋势</h3>
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={lossChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="run" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 10 }} />
                  <Tooltip formatter={(v: unknown) => typeof v === 'number' ? v.toFixed(4) : String(v)} />
                  <Legend />
                  <Line type="monotone" dataKey="loss" name="损失" stroke="#ef4444" strokeWidth={2} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Experiment Cards */}
          <div className="space-y-4">
            {data?.experiments.map((exp, idx) => (
              <ExperimentCard
                key={idx}
                experiment={exp}
                expanded={expanded.has(idx)}
                selectedRuns={selectedRuns}
                onToggle={() => toggleExperiment(idx)}
                onToggleRun={toggleRun}
                allRunsSelected={allRunsSelected(exp.runs)}
                onSelectAll={() => selectAllRuns(exp.runs)}
              />
            ))}
          </div>
        </>
      )}
    </ArchLayout>
  );
};

// ── Sub-components ─────────────────────────────────────────────────────────

const SummaryCard: React.FC<{ label: string; value: string; icon: string }> = ({ label, value, icon }) => (
  <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm hover:shadow-md transition-shadow">
    <div className="flex items-center justify-between mb-2">
      <span className="text-xs text-gray-500">{label}</span>
      <span className="text-lg">{icon}</span>
    </div>
    <div className="text-2xl font-bold text-gray-800">{value}</div>
  </div>
);

const ExperimentCard: React.FC<{
  experiment: Experiment;
  expanded: boolean;
  selectedRuns: Set<string>;
  onToggle: () => void;
  onToggleRun: (runId: string) => void;
  allRunsSelected: boolean;
  onSelectAll: () => void;
}> = ({ experiment, expanded, selectedRuns, onToggle, onToggleRun, allRunsSelected, onSelectAll }) => {
  const finished = experiment.runs.filter(r => r.status === 'FINISHED').length;
  const failed = experiment.runs.filter(r => r.status === 'FAILED').length;

  return (
    <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
      {/* Header */}
      <button
        onClick={onToggle}
        className="w-full px-5 py-4 flex items-center justify-between hover:bg-gray-50 transition-colors text-left"
      >
        <div>
          <h3 className="text-base font-semibold text-gray-800">{experiment.name}</h3>
          {experiment.description && (
            <p className="text-xs text-gray-500 mt-0.5">{experiment.description}</p>
          )}
        </div>
        <div className="flex items-center gap-4">
          <div className="flex gap-3 text-xs">
            <span className="text-green-600 font-medium">完成 {finished}</span>
            {failed > 0 && <span className="text-red-600 font-medium">失败 {failed}</span>}
            <span className="text-gray-500">共 {experiment.runs.length} 个 Run</span>
          </div>
          <svg
            className={`w-5 h-5 text-gray-400 transition-transform ${expanded ? 'rotate-180' : ''}`}
            fill="none" stroke="currentColor" viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>

      {/* Expanded content */}
      {expanded && (
        <div className="border-t border-gray-200">
          <RunComparisonTable
            runs={experiment.runs}
            selectedRuns={selectedRuns}
            onToggleRun={onToggleRun}
            allRunsSelected={allRunsSelected}
            onSelectAll={onSelectAll}
          />
        </div>
      )}
    </div>
  );
};

const RunComparisonTable: React.FC<{
  runs: Run[];
  selectedRuns: Set<string>;
  onToggleRun: (runId: string) => void;
  allRunsSelected: boolean;
  onSelectAll: () => void;
}> = ({ runs, selectedRuns, onToggleRun, allRunsSelected, onSelectAll }) => {
  // Collect all unique param keys
  const allParamKeys = Array.from(new Set(runs.flatMap(r => Object.keys(r.params))));

  return (
    <div className="overflow-x-auto">
      <div className="px-4 py-2 border-b border-gray-100 flex items-center justify-between">
        <span className="text-xs font-medium text-gray-500">Run 对比表</span>
        <button
          onClick={onSelectAll}
          className="text-xs text-blue-600 hover:text-blue-800"
        >
          {allRunsSelected ? '取消全选' : '全选'}
        </button>
      </div>
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-gray-50 text-gray-600 text-left">
            <th className="px-3 py-2.5 w-8">
              <input
                type="checkbox"
                checked={allRunsSelected}
                onChange={onSelectAll}
                className="rounded border-gray-300"
              />
            </th>
            <th className="px-3 py-2.5 font-medium">Run ID</th>
            <th className="px-3 py-2.5 font-medium">状态</th>
            <th className="px-3 py-2.5 font-medium">准确率</th>
            <th className="px-3 py-2.5 font-medium">损失</th>
            <th className="px-3 py-2.5 font-medium">开始时间</th>
            {allParamKeys.map(k => (
              <th key={k} className="px-3 py-2.5 font-medium">
                {paramLabel[k] || k}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {runs.map(r => (
            <tr
              key={r.run_id}
              className={`border-t transition-colors cursor-pointer ${
                selectedRuns.has(r.run_id) ? 'bg-blue-50' : 'hover:bg-gray-50'
              }`}
              onClick={() => onToggleRun(r.run_id)}
            >
              <td className="px-3 py-2.5">
                <input
                  type="checkbox"
                  checked={selectedRuns.has(r.run_id)}
                  onChange={() => onToggleRun(r.run_id)}
                  className="rounded border-gray-300"
                  onClick={e => e.stopPropagation()}
                />
              </td>
              <td className="px-3 py-2.5 font-mono text-xs text-gray-700">{r.run_id}</td>
              <td className="px-3 py-2.5">
                <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${statusColor[r.status]}`}>
                  {statusLabel[r.status]}
                </span>
              </td>
              <td className="px-3 py-2.5">
                <span className="font-mono text-xs text-green-600">
                  {r.metrics.accuracy != null ? r.metrics.accuracy.toFixed(4) : '-'}
                </span>
              </td>
              <td className="px-3 py-2.5">
                <span className={`font-mono text-xs ${r.metrics.loss != null && r.metrics.loss < 1 ? 'text-green-600' : 'text-gray-700'}`}>
                  {r.metrics.loss != null ? r.metrics.loss.toFixed(4) : '-'}
                </span>
              </td>
              <td className="px-3 py-2.5 text-xs text-gray-500">
                {r.start_time ? new Date(r.start_time).toLocaleString('zh-CN') : '-'}
              </td>
              {allParamKeys.map(k => (
                <td key={k} className="px-3 py-2.5 font-mono text-xs text-gray-600">
                  {r.params[k] != null ? String(r.params[k]) : '-'}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default ArchMlflow;
