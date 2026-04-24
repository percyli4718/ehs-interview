import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  PieChart, Pie, Cell, LineChart, Line, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts';
import axios from 'axios';
import ArchLayout from '../components/ArchLayout';

// ─── Type Definitions ───────────────────────────────────────────────

interface CostResponse {
  total_cost_usd: number;
  total_input_tokens: number;
  total_output_tokens: number;
  cost_by_model: Record<string, number>;
  cost_by_day: Record<string, number>;
}

interface ROIData {
  roi_percent: number;
  estimated_human_cost_saved_usd: number;
  estimated_human_hours_saved: number;
}

interface TraceNode {
  id: string;
  name: string;
  latency_ms: number;
  cost_usd: number;
  status: 'success' | 'failed' | 'running';
  timestamp: string;
  input?: string;
  output?: string;
  model?: string;
  observations?: { key: string; value: string }[];
}

interface TraceGraphResponse {
  nodes: TraceNode[];
  edges: { source: string; target: string }[];
  total_traces: number;
}

interface LangfuseTrace {
  id: string;
  name: string;
  latency: number;
  latency_ms?: number;
  cost: number;
  cost_usd?: number;
  status: 'success' | 'failed' | 'running';
  timestamp: string;
  input?: string;
  output?: string;
  model?: string;
  observations?: { key: string; value: string }[];
}

// Unified trace type for UI rendering
interface UnifiedTrace {
  id: string;
  name: string;
  latency_ms: number;
  cost_usd: number;
  status: 'success' | 'failed' | 'running';
  timestamp: string;
  input?: string;
  output?: string;
  model?: string;
  observations?: { key: string; value: string }[];
}

interface LangfuseTracesResponse {
  traces: LangfuseTrace[];
}

interface PromptItem {
  id: string;
  name: string;
  label: string;
  version: number;
  template: string;
  updated_at?: string;
  versions?: { version: number; date: string; note: string }[];
}

interface PromptsResponse {
  prompts: PromptItem[];
}

interface AlertItem {
  id: string;
  name: string;
  budget_usd: number;
  period: 'daily' | 'weekly' | 'monthly';
  current_spend: number;
  enabled: boolean;
}

interface AlertsResponse {
  alerts: AlertItem[];
}

type TabKey = 'dashboard' | 'traces' | 'prompts' | 'alerts';

// ─── Color Palette ──────────────────────────────────────────────────

const COLORS = ['#3b82f6', '#22c55e', '#f59e0b', '#8b5cf6', '#ef4444', '#06b6d4', '#ec4899', '#84cc16'];

// ─── Helper Components ──────────────────────────────────────────────

const StatusBadge: React.FC<{ status: 'success' | 'failed' | 'running' }> = ({ status }) => {
  const map = {
    success: 'bg-green-100 text-green-700',
    failed: 'bg-red-100 text-red-700',
    running: 'bg-blue-100 text-blue-700',
  };
  const labelMap = { success: '成功', failed: '失败', running: '运行中' };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${map[status]}`}>
      {labelMap[status]}
    </span>
  );
};

const ToggleSwitch: React.FC<{ enabled: boolean; onToggle: () => void }> = ({ enabled, onToggle }) => (
  <button
    type="button"
    onClick={onToggle}
    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${enabled ? 'bg-blue-600' : 'bg-gray-300'}`}
    aria-label={enabled ? '禁用' : '启用'}
  >
    <span
      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${enabled ? 'translate-x-6' : 'translate-x-1'}`}
    />
  </button>
);

const Modal: React.FC<{ open: boolean; onClose: () => void; title: string; children: React.ReactNode }> = ({ open, onClose, title, children }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-40" onClick={onClose}>
      <div className="bg-white rounded-xl shadow-xl w-full max-w-2xl mx-4 max-h-[80vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-800">{title}</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl leading-none">&times;</button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  );
};

const highlightVariables = (text: string): React.ReactNode => {
  const regex = /\{\{(\w+)\}\}/g;
  const parts: React.ReactNode[] = [];
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let idx = 0;
  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    parts.push(
      <span key={idx++} className="bg-yellow-200 text-yellow-800 px-1 rounded font-semibold">
        {match[0]}
      </span>
    );
    lastIndex = match.index + match[0].length;
  }
  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts.length > 0 ? parts : text;
};

const extractVariables = (template: string): string[] => {
  const regex = /\{\{(\w+)\}\}/g;
  const vars: string[] = [];
  let match: RegExpExecArray | null;
  while ((match = regex.exec(template)) !== null) {
    if (!vars.includes(match[1])) vars.push(match[1]);
  }
  return vars;
};

// ─── Tab 1: Cost Dashboard ──────────────────────────────────────────

const CostDashboard: React.FC = () => {
  const [costData, setCostData] = useState<CostResponse | null>(null);
  const [roiData, setRoiData] = useState<ROIData | null>(null);
  const [loading, setLoading] = useState(true);
  const [showEvalModal, setShowEvalModal] = useState(false);
  const [selectedMetrics, setSelectedMetrics] = useState<string[]>(['faithfulness']);
  const [selectedDataset, setSelectedDataset] = useState('default');
  const [evalStatus, setEvalStatus] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    try {
      const [costRes, roiRes] = await Promise.all([
        axios.get<CostResponse>('/api/llmops/cost'),
        axios.get<ROIData>('/api/llmops/roi'),
      ]);
      setCostData(costRes.data);
      setRoiData(roiRes.data);
    } catch {
      // API failed - use fallback
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const id = setInterval(fetchData, 60000);
    return () => clearInterval(id);
  }, [fetchData]);

  const handleTriggerEval = async () => {
    try {
      const res = await axios.post('/api/llmops/eval/trigger', {
        dataset: selectedDataset,
        metrics: selectedMetrics,
      });
      setEvalStatus(`评估已触发: ${res.data.eval_id} (${res.data.status})`);
      setTimeout(() => setEvalStatus(null), 5000);
    } catch {
      alert('触发评估失败，请稍后重试');
    }
  };

  const pieData = useMemo(() => {
    if (!costData) return [];
    return Object.entries(costData.cost_by_model || {}).map(([name, value], idx) => ({
      name, value, fill: COLORS[idx % COLORS.length],
    }));
  }, [costData]);

  const lineData = useMemo(() => {
    if (!costData) return [];
    return Object.entries(costData.cost_by_day || {})
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([day, cost]) => ({ day, cost }));
  }, [costData]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
        <span className="ml-3 text-gray-500">加载中...</span>
      </div>
    );
  }

  return (
    <div>
      {/* Top Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <div className="text-sm text-gray-500 mb-1">总成本 (USD)</div>
          <div className="text-2xl font-bold text-gray-800">${costData?.total_cost_usd?.toFixed(2) ?? '0.00'}</div>
        </div>
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <div className="text-sm text-gray-500 mb-1">总输入 Tokens</div>
          <div className="text-2xl font-bold text-gray-800">{(costData?.total_input_tokens ?? 0).toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <div className="text-sm text-gray-500 mb-1">总输出 Tokens</div>
          <div className="text-2xl font-bold text-gray-800">{(costData?.total_output_tokens ?? 0).toLocaleString()}</div>
        </div>
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <div className="text-sm text-gray-500 mb-1">当前 ROI</div>
          <div className={`text-2xl font-bold ${((roiData?.roi_percent ?? 0) > 100) ? 'text-green-600' : 'text-gray-600'}`}>
            {roiData?.roi_percent?.toFixed(1) ?? '0.0'}%
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        {/* Pie Chart: Cost by Model */}
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-4">按模型成本分布</h3>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%" cy="50%"
                  innerRadius={60} outerRadius={100}
                  paddingAngle={3}
                  dataKey="value"
                  label={(entry: any) => `${entry.name} $${entry.value.toFixed(2)}`}
                  labelLine={false}
                >
                  {pieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip formatter={(value: unknown) => `$${Number(value).toFixed(2)}`} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-gray-400">暂无数据</div>
          )}
        </div>

        {/* Line Chart: Cost Trend */}
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-4">成本趋势 (USD/天)</h3>
          {lineData.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={lineData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v: number) => `$${v.toFixed(0)}`} />
                <Tooltip formatter={(value: unknown) => `$${Number(value).toFixed(2)}`} />
                <Legend />
                <Line type="monotone" dataKey="cost" stroke="#3b82f6" name="成本 (USD)" strokeWidth={2} dot={{ r: 2 }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-gray-400">暂无数据</div>
          )}
        </div>
      </div>

      {/* ROI Section */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
        <h3 className="text-sm font-medium text-gray-700 mb-4">ROI 分析</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
          <div className="bg-green-50 rounded-lg p-4 text-center">
            <div className="text-xs text-green-600 mb-1">ROI %</div>
            <div className={`text-3xl font-bold ${(roiData?.roi_percent ?? 0) > 100 ? 'text-green-600' : 'text-gray-600'}`}>
              {roiData?.roi_percent?.toFixed(1) ?? '0.0'}%
            </div>
            {(roiData?.roi_percent ?? 0) > 100 && (
              <div className="text-xs text-green-500 mt-1">表现良好</div>
            )}
          </div>
          <div className="bg-blue-50 rounded-lg p-4 text-center">
            <div className="text-xs text-blue-600 mb-1">预估人工成本节省</div>
            <div className="text-2xl font-bold text-blue-700">${roiData?.estimated_human_cost_saved_usd?.toFixed(2) ?? '0.00'}</div>
          </div>
          <div className="bg-purple-50 rounded-lg p-4 text-center">
            <div className="text-xs text-purple-600 mb-1">预估人工小时节省</div>
            <div className="text-2xl font-bold text-purple-700">{roiData?.estimated_human_hours_saved?.toFixed(0) ?? '0'}h</div>
          </div>
        </div>
        {/* ROI Bar Chart */}
        {roiData && (
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={[
              { name: 'ROI %', value: roiData.roi_percent },
              { name: '成本节省 (百$)', value: (roiData.estimated_human_cost_saved_usd || 0) / 100 },
              { name: '小时节省 (十)', value: (roiData.estimated_human_hours_saved || 0) / 10 },
            ]}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="value" fill="#22c55e" name="值" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Trigger Eval Button */}
      <div className="flex items-center gap-4 mb-4">
        <button
          onClick={() => setShowEvalModal(true)}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium"
        >
          触发评估
        </button>
        {evalStatus && (
          <span className="text-sm text-green-600 bg-green-50 px-3 py-1 rounded-full">{evalStatus}</span>
        )}
      </div>

      {/* Eval Modal */}
      <Modal open={showEvalModal} onClose={() => setShowEvalModal(false)} title="触发评估">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">数据集</label>
            <select
              value={selectedDataset}
              onChange={(e) => setSelectedDataset(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            >
              <option value="default">默认测试集</option>
              <option value="production">生产数据样本</option>
              <option value="edge_cases">边界用例</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">评估指标</label>
            <div className="space-y-2">
              {['faithfulness', 'answer_relevance', 'context_precision', 'hallucination', 'toxicity'].map((m) => (
                <label key={m} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={selectedMetrics.includes(m)}
                    onChange={(e) => {
                      setSelectedMetrics(prev =>
                        e.target.checked ? [...prev, m] : prev.filter(x => x !== m)
                      );
                    }}
                    className="rounded border-gray-300 text-blue-600"
                  />
                  {m}
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-4 border-t">
            <button onClick={() => setShowEvalModal(false)} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800">取消</button>
            <button onClick={handleTriggerEval} className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm">触发</button>
          </div>
        </div>
      </Modal>
    </div>
  );
};

// ─── Tab 2: Trace Explorer ──────────────────────────────────────────

const TraceExplorer: React.FC = () => {
  const [traces, setTraces] = useState<UnifiedTrace[]>([]);
  const [loading, setLoading] = useState(true);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [keyword, setKeyword] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [modelFilter, setModelFilter] = useState<string[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('all');

  const availableModels = useMemo(() => {
    const models = new Set<string>();
    traces.forEach(t => { if (t.model) models.add(t.model); });
    return Array.from(models);
  }, [traces]);

  const fetchData = useCallback(async () => {
    try {
      const [graphRes, langfuseRes] = await Promise.allSettled([
        axios.get<TraceGraphResponse>('/api/llmops/traces'),
        axios.get<LangfuseTracesResponse>('/api/langfuse/traces'),
      ]);
      const normalize = (t: TraceNode | LangfuseTrace): UnifiedTrace => ({
        id: t.id,
        name: t.name,
        latency_ms: ('latency_ms' in t ? t.latency_ms : t.latency) ?? 0,
        cost_usd: ('cost_usd' in t ? t.cost_usd : t.cost) ?? 0,
        status: t.status,
        timestamp: t.timestamp,
        input: t.input,
        output: t.output,
        model: 'model' in t ? t.model : undefined,
        observations: t.observations,
      });

      const nodes: UnifiedTrace[] = [];
      if (graphRes.status === 'fulfilled') {
        nodes.push(...graphRes.value.data.nodes.map(normalize));
      }
      if (langfuseRes.status === 'fulfilled') {
        nodes.push(...langfuseRes.value.data.traces.map(normalize));
      }
      setTraces(nodes);
    } catch {
      // API failed - show empty state
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const id = setInterval(fetchData, 30000);
    return () => clearInterval(id);
  }, [fetchData]);

  // Frontend filtering
  const filtered = useMemo(() => {
    return traces.filter(t => {
      if (keyword && !t.name?.toLowerCase().includes(keyword.toLowerCase()) && !t.id?.toLowerCase().includes(keyword.toLowerCase())) {
        return false;
      }
      if (statusFilter !== 'all' && t.status !== statusFilter) {
        return false;
      }
      if (modelFilter.length > 0 && 'model' in t && t.model && !modelFilter.includes(t.model)) {
        return false;
      }
      if (dateFrom) {
        const traceDate = t.timestamp ? new Date(t.timestamp) : null;
        if (traceDate && traceDate < new Date(dateFrom)) return false;
      }
      if (dateTo) {
        const traceDate = t.timestamp ? new Date(t.timestamp) : null;
        if (traceDate && traceDate > new Date(dateTo + 'T23:59:59')) return false;
      }
      return true;
    });
  }, [traces, keyword, statusFilter, modelFilter, dateFrom, dateTo]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
        <span className="ml-3 text-gray-500">加载 Trace 数据...</span>
      </div>
    );
  }

  return (
    <div>
      {/* Filters */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-4">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          <div>
            <label className="block text-xs text-gray-500 mb-1">起始日期</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-500 mb-1">截止日期</label>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-500 mb-1">状态</label>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
            >
              <option value="all">全部</option>
              <option value="success">成功</option>
              <option value="failed">失败</option>
              <option value="running">运行中</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-gray-500 mb-1">关键词搜索</label>
            <input
              type="text"
              placeholder="搜索名称或ID..."
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-500 mb-1">模型筛选</label>
            <div className="flex flex-wrap gap-1 mt-1">
              {availableModels.map(m => (
                <label key={m} className="flex items-center gap-1 text-xs">
                  <input
                    type="checkbox"
                    checked={modelFilter.includes(m)}
                    onChange={(e) => {
                      setModelFilter(prev => e.target.checked ? [...prev, m] : prev.filter(x => x !== m));
                    }}
                    className="rounded border-gray-300 text-blue-600"
                  />
                  {m}
                </label>
              ))}
            </div>
          </div>
        </div>
        <div className="mt-2 text-xs text-gray-400">
          显示 {filtered.length} / {traces.length} 条
        </div>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-600 text-left">
              <th className="px-4 py-3 font-medium">ID</th>
              <th className="px-4 py-3 font-medium">名称</th>
              <th className="px-4 py-3 font-medium text-right">延迟 (ms)</th>
              <th className="px-4 py-3 font-medium text-right">成本 (USD)</th>
              <th className="px-4 py-3 font-medium">状态</th>
              <th className="px-4 py-3 font-medium">时间</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">无匹配数据</td></tr>
            ) : filtered.map((t) => (
              <React.Fragment key={t.id}>
                <tr
                  className="border-t hover:bg-gray-50 cursor-pointer"
                  onClick={() => setExpandedId(expandedId === t.id ? null : t.id)}
                >
                  <td className="px-4 py-2.5 font-mono text-xs text-gray-500">
                    {t.id.length > 12 ? `${t.id.slice(0, 12)}...` : t.id}
                  </td>
                  <td className="px-4 py-2.5 font-medium text-gray-700">{t.name}</td>
                  <td className="px-4 py-2.5 text-right text-xs text-gray-600">{t.latency_ms}</td>
                  <td className="px-4 py-2.5 text-right text-xs text-gray-600">${t.cost_usd.toFixed(4)}</td>
                  <td className="px-4 py-2.5"><StatusBadge status={t.status} /></td>
                  <td className="px-4 py-2.5 text-xs text-gray-500">
                    {t.timestamp ? new Date(t.timestamp).toLocaleString('zh-CN') : '-'}
                  </td>
                </tr>
                {expandedId === t.id && (
                  <tr className="bg-gray-50">
                    <td colSpan={6} className="px-4 py-4">
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-xs font-medium text-gray-500 mb-1">Input</div>
                          <pre className="bg-white rounded border border-gray-200 p-3 text-xs font-mono max-h-48 overflow-y-auto whitespace-pre-wrap break-words">
                            {(t.input ?? 'N/A').slice(0, 500)}
                            {(t.input?.length ?? 0) > 500 && '\n... (已截断)'}
                          </pre>
                        </div>
                        <div>
                          <div className="text-xs font-medium text-gray-500 mb-1">Output</div>
                          <pre className="bg-white rounded border border-gray-200 p-3 text-xs font-mono max-h-48 overflow-y-auto whitespace-pre-wrap break-words">
                            {(t.output ?? 'N/A').slice(0, 500)}
                            {(t.output?.length ?? 0) > 500 && '\n... (已截断)'}
                          </pre>
                        </div>
                      </div>
                      {t.observations && t.observations.length > 0 && (
                        <div className="mt-3">
                          <div className="text-xs font-medium text-gray-500 mb-2">Observations</div>
                          <div className="space-y-1">
                            {t.observations.map((obs, idx) => (
                              <div key={idx} className="flex gap-2 text-xs bg-white rounded border border-gray-200 px-3 py-2">
                                <span className="font-mono text-blue-600 font-medium">{obs.key}:</span>
                                <span className="text-gray-600">{obs.value}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </td>
                  </tr>
                )}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// ─── Tab 3: Prompt Management ───────────────────────────────────────

const PromptManagement: React.FC = () => {
  const [prompts, setPrompts] = useState<PromptItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingPrompt, setEditingPrompt] = useState<PromptItem | null>(null);
  const [editTemplate, setEditTemplate] = useState('');
  const [versionNote, setVersionNote] = useState('');
  const [showTestModal, setShowTestModal] = useState(false);
  const [testPromptId, setTestPromptId] = useState<string | null>(null);
  const [testVariables, setTestVariables] = useState<Record<string, string>>({});
  const [testOutput, setTestOutput] = useState<string | null>(null);
  const [testLoading, setTestLoading] = useState(false);
  const [showHistory, setShowHistory] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    try {
      const res = await axios.get<PromptsResponse>('/api/llmops/prompts');
      setPrompts(res.data.prompts);
    } catch {
      alert('加载 Prompt 列表失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const openEdit = (p: PromptItem) => {
    setEditingPrompt(p);
    setEditTemplate(p.template);
    setVersionNote('');
  };

  const handleSave = async () => {
    if (!editingPrompt) return;
    try {
      const res = await axios.put(`/api/llmops/prompts/${editingPrompt.id}`, {
        template: editTemplate,
        version_note: versionNote,
      });
      setPrompts(prev => prev.map(p =>
        p.id === editingPrompt.id ? { ...p, version: res.data.version, template: editTemplate } : p
      ));
      setEditingPrompt(null);
    } catch {
      alert('保存 Prompt 失败');
    }
  };

  const openTest = (p: PromptItem) => {
    setTestPromptId(p.id);
    const vars = extractVariables(p.template);
    setTestVariables(Object.fromEntries(vars.map(v => [v, ''])));
    setTestOutput(null);
    setShowTestModal(true);
  };

  const handleTestPrompt = async () => {
    if (!testPromptId) return;
    setTestLoading(true);
    setTestOutput(null);
    try {
      // Simulate: in production this would call the LLM endpoint
      const prompt = prompts.find(p => p.id === testPromptId);
      if (!prompt) {
        alert('Prompt 未找到');
        return;
      }
      let rendered = prompt.template;
      Object.entries(testVariables).forEach(([k, v]) => {
        rendered = rendered.split(`{{${k}}}`).join(v);
      });
      // Simulate API call delay
      await new Promise(r => setTimeout(r, 1500));
      setTestOutput(`[模拟 LLM 输出]\n\n渲染后的 Prompt:\n\n${rendered}`);
    } catch {
      alert('测试 Prompt 失败');
    } finally {
      setTestLoading(false);
    }
  };

  const handleRevert = async (p: PromptItem, targetVersion: number) => {
    try {
      await axios.put(`/api/llmops/prompts/${p.id}`, {
        version: targetVersion,
        version_note: `回退到版本 ${targetVersion}`,
      });
      fetchData();
    } catch {
      alert('回退失败');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
        <span className="ml-3 text-gray-500">加载 Prompt 数据...</span>
      </div>
    );
  }

  return (
    <div>
      {/* Prompt List */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-6">
        <div className="px-4 py-3 bg-gray-50 border-b border-gray-200 flex items-center justify-between">
          <h3 className="text-sm font-medium text-gray-700">Prompt 模板列表 ({prompts.length})</h3>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-600 text-left">
              <th className="px-4 py-3 font-medium">名称</th>
              <th className="px-4 py-3 font-medium">标签</th>
              <th className="px-4 py-3 font-medium text-right">当前版本</th>
              <th className="px-4 py-3 font-medium">更新时间</th>
              <th className="px-4 py-3 font-medium text-right">操作</th>
            </tr>
          </thead>
          <tbody>
            {prompts.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-gray-400">暂无 Prompt 数据</td></tr>
            ) : prompts.map(p => (
              <tr key={p.id} className="border-t hover:bg-gray-50">
                <td className="px-4 py-2.5 font-medium text-gray-700">{p.name}</td>
                <td className="px-4 py-2.5">
                  <span className="bg-blue-50 text-blue-700 px-2 py-0.5 rounded-full text-xs">{p.label}</span>
                </td>
                <td className="px-4 py-2.5 text-right font-mono text-xs">v{p.version}</td>
                <td className="px-4 py-2.5 text-xs text-gray-500">
                  {p.updated_at ? new Date(p.updated_at).toLocaleString('zh-CN') : '-'}
                </td>
                <td className="px-4 py-2.5 text-right">
                  <div className="flex items-center justify-end gap-2">
                    <button
                      onClick={() => openEdit(p)}
                      className="text-xs text-blue-600 hover:text-blue-800 font-medium"
                    >
                      编辑
                    </button>
                    <button
                      onClick={() => openTest(p)}
                      className="text-xs text-green-600 hover:text-green-800 font-medium"
                    >
                      测试
                    </button>
                    <button
                      onClick={() => setShowHistory(showHistory === p.id ? null : p.id)}
                      className="text-xs text-gray-500 hover:text-gray-700 font-medium"
                    >
                      历史
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Version History (inline expandable) */}
      {showHistory && (
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
          <h3 className="text-sm font-medium text-gray-700 mb-3">
            版本历史 - {prompts.find(p => p.id === showHistory)?.name}
          </h3>
          <div className="space-y-2">
            {(prompts.find(p => p.id === showHistory)?.versions ?? [
              { version: 2, date: new Date().toISOString(), note: '当前版本' },
              { version: 1, date: new Date(Date.now() - 86400000).toISOString(), note: '初始版本' },
            ]).map(v => (
              <div key={v.version} className="flex items-center justify-between bg-gray-50 rounded-lg px-4 py-2 text-sm">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded">v{v.version}</span>
                  <span className="text-xs text-gray-500">{new Date(v.date).toLocaleString('zh-CN')}</span>
                  <span className="text-xs text-gray-600">{v.note}</span>
                </div>
                <button
                  onClick={() => {
                    const p = prompts.find(x => x.id === showHistory);
                    if (p) handleRevert(p, v.version);
                  }}
                  className="text-xs text-orange-600 hover:text-orange-800 font-medium"
                >
                  回退
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Edit Modal */}
      <Modal open={!!editingPrompt} onClose={() => setEditingPrompt(null)} title={`编辑 Prompt: ${editingPrompt?.name}`}>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">模板内容</label>
            <textarea
              value={editTemplate}
              onChange={(e) => setEditTemplate(e.target.value)}
              className="w-full h-48 border border-gray-300 rounded-lg px-3 py-2 text-sm font-mono resize-y"
            />
          </div>
          {/* Variable detection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">变量检测</label>
            <div className="bg-gray-50 rounded-lg p-3 text-sm font-mono whitespace-pre-wrap break-words max-h-32 overflow-y-auto">
              {highlightVariables(editTemplate)}
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">版本备注</label>
            <input
              type="text"
              value={versionNote}
              onChange={(e) => setVersionNote(e.target.value)}
              placeholder="描述本次变更..."
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 pt-4 border-t">
            <button onClick={() => setEditingPrompt(null)} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800">取消</button>
            <button onClick={handleSave} className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm">保存 (v{(editingPrompt?.version ?? 0) + 1})</button>
          </div>
        </div>
      </Modal>

      {/* Test Modal */}
      <Modal open={showTestModal} onClose={() => setShowTestModal(false)} title="测试 Prompt">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">变量输入</label>
            {Object.keys(testVariables).length === 0 ? (
              <div className="text-sm text-gray-400">该模板没有变量</div>
            ) : (
              <div className="space-y-2">
                {Object.entries(testVariables).map(([k, v]) => (
                  <div key={k}>
                    <label className="block text-xs text-gray-500 mb-0.5">{k}</label>
                    <input
                      type="text"
                      value={v}
                      onChange={(e) => setTestVariables(prev => ({ ...prev, [k]: e.target.value }))}
                      placeholder={`输入 {{${k}}} 的值`}
                      className="w-full border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
                    />
                  </div>
                ))}
              </div>
            )}
          </div>
          <div className="flex justify-end gap-2 pt-4 border-t">
            <button onClick={() => setShowTestModal(false)} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800">关闭</button>
            <button onClick={handleTestPrompt} disabled={testLoading} className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm disabled:opacity-50">
              {testLoading ? (
                <span className="flex items-center gap-2">
                  <span className="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full" />
                  测试中...
                </span>
              ) : '测试'}
            </button>
          </div>
          {testOutput !== null && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">LLM 输出</label>
              <pre className="bg-gray-50 rounded-lg p-4 text-sm font-mono whitespace-pre-wrap break-words max-h-64 overflow-y-auto border border-gray-200">
                {testOutput}
              </pre>
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
};

// ─── Tab 4: Cost Alerts ─────────────────────────────────────────────

const CostAlerts: React.FC = () => {
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newAlertName, setNewAlertName] = useState('');
  const [newAlertBudget, setNewAlertBudget] = useState(10);
  const [newAlertPeriod, setNewAlertPeriod] = useState<'daily' | 'weekly' | 'monthly'>('daily');

  const fetchData = useCallback(async () => {
    try {
      const res = await axios.get<AlertsResponse>('/api/llmops/cost/alerts');
      setAlerts(res.data.alerts);
    } catch {
      alert('加载告警列表失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const id = setInterval(fetchData, 30000);
    return () => clearInterval(id);
  }, [fetchData]);

  const handleCreate = async () => {
    if (!newAlertName.trim()) {
      alert('请输入告警名称');
      return;
    }
    try {
      const res = await axios.post('/api/llmops/cost/alerts', {
        name: newAlertName,
        budget_usd: newAlertBudget,
        period: newAlertPeriod,
      });
      setAlerts(prev => [...prev, {
        id: res.data.id,
        name: res.data.name,
        budget_usd: res.data.budget_usd,
        period: res.data.period,
        current_spend: 0,
        enabled: true,
      }]);
      setShowCreateModal(false);
      setNewAlertName('');
      setNewAlertBudget(10);
      setNewAlertPeriod('daily');
    } catch {
      alert('创建告警失败');
    }
  };

  const handleToggle = async (id: string) => {
    try {
      // Optimistic update
      setAlerts(prev => prev.map(a => a.id === id ? { ...a, enabled: !a.enabled } : a));
      // In production, would call: axios.put(`/api/llmops/cost/alerts/${id}`, { enabled: ... })
    } catch {
      alert('切换告警状态失败');
      fetchData();
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
        <span className="ml-3 text-gray-500">加载告警数据...</span>
      </div>
    );
  }

  return (
    <div>
      {/* Create Button */}
      <div className="mb-4">
        <button
          onClick={() => setShowCreateModal(true)}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium"
        >
          + 创建告警
        </button>
      </div>

      {/* Alert Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {alerts.length === 0 ? (
          <div className="col-span-full bg-white rounded-xl shadow border border-gray-200 p-8 text-center text-gray-400">
            暂无告警规则，点击"创建告警"添加
          </div>
        ) : alerts.map(a => {
          const pct = a.budget_usd > 0 ? Math.min((a.current_spend / a.budget_usd) * 100, 100) : 0;
          const overBudget = a.current_spend > a.budget_usd;
          const triggered = overBudget && a.enabled;

          return (
            <div
              key={a.id}
              className={`rounded-xl shadow border p-4 transition-colors ${
                triggered
                  ? 'bg-red-50 border-red-300'
                  : pct > 80
                    ? 'bg-yellow-50 border-yellow-300'
                    : 'bg-white border-gray-200'
              }`}
            >
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <h4 className="text-sm font-medium text-gray-800">{a.name}</h4>
                  {triggered && (
                    <span className="bg-red-600 text-white text-xs px-2 py-0.5 rounded-full font-medium animate-pulse">
                      已触发
                    </span>
                  )}
                  {!a.enabled && (
                    <span className="bg-gray-200 text-gray-500 text-xs px-2 py-0.5 rounded-full">已禁用</span>
                  )}
                </div>
                <ToggleSwitch enabled={a.enabled} onToggle={() => handleToggle(a.id)} />
              </div>

              {/* Progress Bar */}
              <div className="mb-3">
                <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                  <span>当前: ${a.current_spend.toFixed(2)}</span>
                  <span>预算: ${a.budget_usd.toFixed(2)}</span>
                </div>
                <div className={`w-full h-2 rounded-full overflow-hidden ${overBudget ? 'bg-red-200' : 'bg-gray-200'}`}>
                  <div
                    className={`h-full rounded-full transition-all ${
                      overBudget ? 'bg-red-500' : pct > 80 ? 'bg-yellow-500' : 'bg-blue-500'
                    }`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <div className="text-xs text-gray-500 mt-1">
                  {pct.toFixed(0)}% 已使用
                </div>
              </div>

              {/* Period Badge */}
              <div className="flex items-center gap-2">
                <span className={`text-xs px-2 py-0.5 rounded-full ${
                  a.period === 'daily' ? 'bg-blue-100 text-blue-700' :
                  a.period === 'weekly' ? 'bg-purple-100 text-purple-700' :
                  'bg-orange-100 text-orange-700'
                }`}>
                  {a.period === 'daily' ? '每日' : a.period === 'weekly' ? '每周' : '每月'}
                </span>
                {overBudget && (
                  <span className="text-xs text-red-600 font-medium">
                    超出预算 ${(a.current_spend - a.budget_usd).toFixed(2)}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Create Modal */}
      <Modal open={showCreateModal} onClose={() => setShowCreateModal(false)} title="创建成本告警">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">告警名称</label>
            <input
              type="text"
              value={newAlertName}
              onChange={(e) => setNewAlertName(e.target.value)}
              placeholder="例如：每日 API 成本告警"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">预算金额 (USD)</label>
            <input
              type="number"
              value={newAlertBudget}
              onChange={(e) => setNewAlertBudget(parseFloat(e.target.value) || 0)}
              min={0}
              step={0.01}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">告警周期</label>
            <div className="flex gap-2">
              {(['daily', 'weekly', 'monthly'] as const).map(p => (
                <button
                  key={p}
                  onClick={() => setNewAlertPeriod(p)}
                  className={`flex-1 py-2 text-sm rounded-lg border transition-colors ${
                    newAlertPeriod === p
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-white text-gray-600 border-gray-300 hover:border-blue-400'
                  }`}
                >
                  {p === 'daily' ? '每日' : p === 'weekly' ? '每周' : '每月'}
                </button>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-4 border-t">
            <button onClick={() => setShowCreateModal(false)} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800">取消</button>
            <button onClick={handleCreate} className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm">创建</button>
          </div>
        </div>
      </Modal>
    </div>
  );
};

// ─── Main Component ─────────────────────────────────────────────────

const LLMOpsCost: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabKey>('dashboard');

  const tabs: { key: TabKey; label: string }[] = [
    { key: 'dashboard', label: '成本仪表盘' },
    { key: 'traces', label: 'Trace 探索器' },
    { key: 'prompts', label: 'Prompt 管理' },
    { key: 'alerts', label: '成本告警' },
  ];

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">LLMOps 成本与 ROI</h1>
        <p className="text-gray-500 text-sm mt-1">LLM 调用成本分析 · Token 消耗统计 · ROI 评估 · Trace 链路追踪 · Prompt 管理 · 成本告警</p>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-1 mb-6 bg-gray-100 rounded-lg p-1 w-fit">
        {tabs.map(tab => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
              activeTab === tab.key
                ? 'bg-white text-blue-700 shadow'
                : 'text-gray-600 hover:text-gray-800'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {activeTab === 'dashboard' && <CostDashboard />}
      {activeTab === 'traces' && <TraceExplorer />}
      {activeTab === 'prompts' && <PromptManagement />}
      {activeTab === 'alerts' && <CostAlerts />}
    </ArchLayout>
  );
};

export default LLMOpsCost;
