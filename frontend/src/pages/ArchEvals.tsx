import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import axios from 'axios';
import ArchLayout from '../components/ArchLayout';

type MetricKey = 'faithfulness' | 'contextRecall' | 'contextPrecision' | 'answerRelevance' | 'toolCallAccuracy' | 'workflowCompleteness';

const metricLabels: Record<MetricKey, string> = {
  faithfulness: 'Faithfulness',
  contextRecall: 'Context Recall',
  contextPrecision: 'Context Precision',
  answerRelevance: 'Answer Relevance',
  toolCallAccuracy: 'Tool Call Accuracy',
  workflowCompleteness: 'Workflow Completeness',
};

const metricColors: Record<MetricKey, string> = {
  faithfulness: '#3b82f6',
  contextRecall: '#22c55e',
  contextPrecision: '#f59e0b',
  answerRelevance: '#8b5cf6',
  toolCallAccuracy: '#06b6d4',
  workflowCompleteness: '#ef4444',
};

const ciGateThresholds = {
  ragas: { faithfulness: 0.7, contextRecall: 0.6, contextPrecision: 0.6, answerRelevance: 0.7 },
  agentEvals: { toolCallAccuracy: 0.8, workflowCompleteness: 0.9 },
};

interface EvalHistoryResponse {
  evaluations: Array<{
    id: string;
    timestamp: string;
    faithfulness: number;
    context_recall: number;
    context_precision: number;
    answer_relevance: number;
    tool_call_accuracy: number;
    workflow_completeness: number;
    passed: boolean;
  }>;
}

interface EvalResult {
  id: string;
  timestamp: string;
  faithfulness: number;
  contextRecall: number;
  contextPrecision: number;
  answerRelevance: number;
  toolCallAccuracy: number;
  workflowCompleteness: number;
  passed: boolean;
}

function transformApiEval(raw: EvalHistoryResponse['evaluations'][0]): EvalResult {
  return {
    id: raw.id,
    timestamp: raw.timestamp.replace('T', ' ').substring(0, 16),
    faithfulness: raw.faithfulness,
    contextRecall: raw.context_recall,
    contextPrecision: raw.context_precision,
    answerRelevance: raw.answer_relevance,
    toolCallAccuracy: raw.tool_call_accuracy,
    workflowCompleteness: raw.workflow_completeness,
    passed: raw.passed,
  };
}

const ArchEvals: React.FC = () => {
  const [results, setResults] = useState<EvalResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedMetrics, setSelectedMetrics] = useState<MetricKey[]>(['faithfulness', 'contextRecall', 'contextPrecision']);
  const [filterPass, setFilterPass] = useState<'all' | 'passed' | 'failed'>('all');

  useEffect(() => {
    const fetchEvals = async () => {
      try {
        setLoading(true);
        setError('');
        const resp = await axios.get<EvalHistoryResponse>('/api/evals/history');
        const transformed = resp.data.evaluations.map(transformApiEval);
        setResults(transformed);
      } catch (err: unknown) {
        const message = axios.isAxiosError(err)
          ? `请求失败: ${err.response?.status} ${err.response?.statusText || err.message}`
          : `请求失败: ${err instanceof Error ? err.message : '未知错误'}`;
        setError(message);
      } finally {
        setLoading(false);
      }
    };
    fetchEvals();
  }, []);

  const filtered = filterPass === 'all' ? results : results.filter(r => filterPass === 'passed' ? r.passed : !r.passed);

  const chartData = results.map(r => ({
    time: r.timestamp.split(' ')[0],
    faithfulness: r.faithfulness,
    contextRecall: r.contextRecall,
    contextPrecision: r.contextPrecision,
    answerRelevance: r.answerRelevance,
  }));

  const latest = results[results.length - 1];
  const passRate = results.length > 0 ? Math.round((results.filter(r => r.passed).length / results.length) * 100) : 0;

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">RAG 评估</h1>
        <p className="text-gray-500 text-sm mt-1">Ragas 框架 · CI 门禁 · 多指标趋势分析</p>
      </div>

      {loading && (
        <div className="mb-4 text-center text-gray-500">加载中...</div>
      )}

      {error && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {!loading && results.length > 0 && (
        <>
          {/* Summary Cards */}
          <div className="grid grid-cols-4 gap-4 mb-6">
            <SummaryCard label="最新 Faithfulness" value={latest.faithfulness} threshold={ciGateThresholds.ragas.faithfulness} />
            <SummaryCard label="最新 Recall" value={latest.contextRecall} threshold={ciGateThresholds.ragas.contextRecall} />
            <SummaryCard label="通过率" value={`${passRate}%`} threshold={80} isPercent />
            <SummaryCard label="总评估次数" value={results.length.toString()} />
          </div>

          {/* Ragas Trend Chart */}
          <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-medium text-gray-700">Ragas 评分趋势</h3>
              <div className="flex gap-2">
                {(['faithfulness', 'contextRecall', 'contextPrecision', 'answerRelevance'] as MetricKey[]).map(m => (
                  <button
                    key={m}
                    onClick={() => setSelectedMetrics(prev => prev.includes(m) ? prev.filter(x => x !== m) : [...prev, m])}
                    className={`text-xs px-2 py-1 rounded border transition-colors ${
                      selectedMetrics.includes(m) ? 'text-white' : 'text-gray-500 border-gray-200'
                    }`}
                    style={selectedMetrics.includes(m) ? { backgroundColor: metricColors[m] } : {}}
                  >
                    {metricLabels[m]}
                  </button>
                ))}
              </div>
            </div>
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="time" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                <Tooltip formatter={(v: unknown, name: unknown) => {
                  const val = typeof v === 'number' ? v.toFixed(3) : String(v);
                  const label = typeof name === 'string' ? metricLabels[name as MetricKey] || name : '';
                  return [val, label];
                }} />
                <Legend />
                {selectedMetrics.map(m => (
                  <Line key={m} type="monotone" dataKey={m} stroke={metricColors[m]} strokeWidth={2} dot={{ r: 3 }} name={metricLabels[m]} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* CI Gate Status */}
          <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
            <h3 className="text-sm font-medium text-gray-700 mb-3">CI 门禁状态 (最新评估)</h3>
            <div className="grid grid-cols-2 gap-3">
              {(Object.entries(ciGateThresholds.ragas) as [MetricKey, number][]).map(([key, threshold]) => {
                const value = latest[key];
                const pass = value >= threshold;
                return (
                  <div key={key} className={`flex items-center justify-between px-3 py-2 rounded-lg border ${pass ? 'border-green-200 bg-green-50' : 'border-red-200 bg-red-50'}`}>
                    <span className="text-sm">{metricLabels[key]}</span>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-sm">{value.toFixed(2)}</span>
                      <span className="text-xs text-gray-500">≥ {threshold}</span>
                      <span className="text-lg">{pass ? '✅' : '❌'}</span>
                    </div>
                  </div>
                );
              })}
              {(Object.entries(ciGateThresholds.agentEvals) as [MetricKey, number][]).map(([key, threshold]) => {
                const value = latest[key];
                const pass = value >= threshold;
                return (
                  <div key={key} className={`flex items-center justify-between px-3 py-2 rounded-lg border ${pass ? 'border-green-200 bg-green-50' : 'border-red-200 bg-red-50'}`}>
                    <span className="text-sm">{metricLabels[key]}</span>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-sm">{value.toFixed(2)}</span>
                      <span className="text-xs text-gray-500">≥ {threshold}</span>
                      <span className="text-lg">{pass ? '✅' : '❌'}</span>
                    </div>
                  </div>
                );
              })}
            </div>
            <div className={`mt-3 text-center py-2 rounded-lg text-sm font-medium ${latest.passed ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
              CI Gate: {latest.passed ? '✅ ALL CHECKS PASSED' : '❌ SOME CHECKS FAILED'}
            </div>
          </div>

          {/* Eval Results Table */}
          <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
              <span className="text-sm font-medium text-gray-700">评估历史</span>
              <div className="flex gap-1 bg-gray-100 rounded-md p-0.5">
                {(['all', 'passed', 'failed'] as const).map(f => (
                  <button
                    key={f}
                    onClick={() => setFilterPass(f)}
                    className={`px-2.5 py-1 rounded text-xs font-medium ${filterPass === f ? 'bg-white shadow text-gray-900' : 'text-gray-500'}`}
                  >
                    {f === 'all' ? '全部' : f === 'passed' ? '通过' : '失败'}
                  </button>
                ))}
              </div>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 text-gray-600 text-left">
                  <th className="px-4 py-3 font-medium">ID</th>
                  <th className="px-4 py-3 font-medium">时间</th>
                  <th className="px-4 py-3 font-medium">Faithfulness</th>
                  <th className="px-4 py-3 font-medium">Recall</th>
                  <th className="px-4 py-3 font-medium">Precision</th>
                  <th className="px-4 py-3 font-medium">Relevance</th>
                  <th className="px-4 py-3 font-medium">Tool Call</th>
                  <th className="px-4 py-3 font-medium">Workflow</th>
                  <th className="px-4 py-3 font-medium text-center">CI</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(r => (
                  <tr key={r.id} className="border-t hover:bg-gray-50">
                    <td className="px-4 py-2.5 font-mono text-xs">{r.id}</td>
                    <td className="px-4 py-2.5 text-xs text-gray-500">{r.timestamp}</td>
                    <td className="px-4 py-2.5"><MetricCell value={r.faithfulness} threshold={ciGateThresholds.ragas.faithfulness} /></td>
                    <td className="px-4 py-2.5"><MetricCell value={r.contextRecall} threshold={ciGateThresholds.ragas.contextRecall} /></td>
                    <td className="px-4 py-2.5"><MetricCell value={r.contextPrecision} threshold={ciGateThresholds.ragas.contextPrecision} /></td>
                    <td className="px-4 py-2.5"><MetricCell value={r.answerRelevance} threshold={ciGateThresholds.ragas.answerRelevance} /></td>
                    <td className="px-4 py-2.5"><MetricCell value={r.toolCallAccuracy} threshold={ciGateThresholds.agentEvals.toolCallAccuracy} /></td>
                    <td className="px-4 py-2.5"><MetricCell value={r.workflowCompleteness} threshold={ciGateThresholds.agentEvals.workflowCompleteness} /></td>
                    <td className="px-4 py-2.5 text-center">
                      <span className={`text-lg ${r.passed ? '' : 'opacity-50'}`}>{r.passed ? '✅' : '❌'}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </ArchLayout>
  );
};

const SummaryCard: React.FC<{ label: string; value: string | number; threshold?: number; isPercent?: boolean }> = ({ label, value, threshold, isPercent }) => {
  const num = typeof value === 'number' ? value : parseFloat(value as string);
  const pass = threshold !== undefined ? (isPercent ? num >= threshold : num >= threshold) : true;
  return (
    <div className={`rounded-xl border p-4 ${pass ? 'bg-white border-gray-200' : 'bg-red-50 border-red-200'}`}>
      <div className="text-xs text-gray-500 mb-1">{label}</div>
      <div className={`text-2xl font-bold ${pass ? 'text-gray-800' : 'text-red-600'}`}>
        {typeof value === 'number' ? value.toFixed(2) : value}
      </div>
      {threshold !== undefined && (
        <div className="text-xs text-gray-400 mt-1">阈值 ≥ {threshold}{isPercent ? '%' : ''}</div>
      )}
    </div>
  );
};

const MetricCell: React.FC<{ value: number; threshold: number }> = ({ value, threshold }) => (
  <span className={`font-mono text-xs ${value >= threshold ? 'text-green-600' : 'text-red-600'}`}>
    {value.toFixed(2)} {value >= threshold ? '✅' : '❌'}
  </span>
);

export default ArchEvals;
