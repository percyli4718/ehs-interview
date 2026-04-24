import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, LineChart, Line, Legend } from 'recharts';
import ArchLayout from '../components/ArchLayout';

// ─── Type Definitions ───────────────────────────────────────────────

interface SpanChild {
  id: string;
  name: string;
  type: string;
  startTime: number;
  endTime: number;
  status: string;
  metadata?: Record<string, string>;
}

interface Trace {
  id: string;
  name: string;
  type: string;
  startTime: number;
  endTime: number;
  status: string;
  children: SpanChild[];
}

interface Experiment {
  name: string;
  status: string;
  params: Record<string, string>;
  metrics: { faithfulness: number; context_recall: number; context_precision: number; answer_relevance: number };
  createdAt: string;
}

interface TokenUsage {
  time: string;
  input: number;
  output: number;
}

interface LatencyPoint {
  range: string;
  average: number;
  yesterday: number;
  today: number;
}

interface PromptVersion {
  id: string;
  promptName: string;
  version: string;
  status: 'active' | 'archived' | 'draft';
  faithfulness: number;
  contextRecall: number;
  answerRelevance: number;
  tokensAvg: number;
  latencyAvg: number;
  changedBy: string;
  changeNote: string;
  createdAt: string;
}

interface AgentEvalTrendPoint {
  date: string;
  toolCallAccuracy: number;
  workflowCompleteness: number;
  responseRelevance: number;
  selfReflection: number;
  safetyScore: number;
  costEfficiency: number;
}

interface AgentEvalScores {
  toolCallAccuracy: number;
  workflowCompleteness: number;
  responseRelevance: number;
  selfReflection: number;
  safetyScore: number;
  costEfficiency: number;
}

interface LlmopsResponse {
  traces: Trace[];
  experiments: Experiment[];
  tokenUsage: TokenUsage[];
  latencyDistribution: LatencyPoint[];
  agentEvalScores: AgentEvalScores;
  agentEvalTrend: AgentEvalTrendPoint[];
  promptVersions: PromptVersion[];
}

type TabType = 'traces' | 'experiments' | 'scores' | 'tokens' | 'latency' | 'prompts';

// ─── Main Component ─────────────────────────────────────────────────

const ArchLlmops: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabType>('traces');
  const [expandedTrace, setExpandedTrace] = useState<string | null>(null);
  const [data, setData] = useState<LlmopsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await axios.get<LlmopsResponse>('/api/infra/llmops');
        setData(res.data);
      } catch (err) {
        setError(`Failed to load LLMOps data: ${err instanceof Error ? err.message : 'Unknown error'}`);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const tabs: { id: TabType; label: string; icon: string }[] = [
    { id: 'traces', label: 'Span 追踪', icon: '🔍' },
    { id: 'experiments', label: 'MLflow 实验', icon: '🧪' },
    { id: 'scores', label: 'AgentEvals', icon: '📊' },
    { id: 'tokens', label: 'Token 用量', icon: '🔢' },
    { id: 'latency', label: '延迟分布', icon: '⏱️' },
    { id: 'prompts', label: 'Prompt 版本', icon: '📝' },
  ];

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">LLMOps 可观测性</h1>
        <p className="text-gray-500 text-sm mt-1">LangFuse 分布式追踪 · MLflow 实验管理 · AgentEvals 评分</p>
      </div>

      {error && (
        <div className="mb-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
          <button onClick={() => setError(null)} className="ml-3 text-red-500 hover:text-red-700">关闭</button>
        </div>
      )}

      {loading ? (
        <div className="text-center py-20 text-gray-400 text-sm">加载中...</div>
      ) : data ? (
        <>
          <div className="flex gap-2 mb-6">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  activeTab === tab.id ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }`}
              >
                {tab.icon} {tab.label}
              </button>
            ))}
          </div>

          {activeTab === 'traces' && (
            <div className="space-y-3">
              {data.traces.map(trace => {
                const expanded = expandedTrace === trace.id;
                const typeColor: Record<string, string> = { rag: 'bg-blue-500', chain: 'bg-purple-500', tool: 'bg-gray-500', llm: 'bg-green-500', embedding: 'bg-cyan-500' };
                return (
                  <div key={trace.id} className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
                    <button
                      onClick={() => setExpandedTrace(expanded ? null : trace.id)}
                      className="w-full px-4 py-3 flex items-center gap-3 text-left hover:bg-gray-50"
                    >
                      <span className={`px-2 py-0.5 rounded text-xs font-medium text-white ${typeColor[trace.type] || 'bg-gray-400'}`}>
                        {trace.type.toUpperCase()}
                      </span>
                      <span className="font-mono text-sm font-medium">{trace.name}</span>
                      <span className="text-xs text-gray-500">{trace.endTime}ms</span>
                      <span className={`text-xs px-2 py-0.5 rounded ${trace.status === 'success' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                        {trace.status === 'success' ? '✅ 成功' : '❌ 错误'}
                      </span>
                      <span className="ml-auto text-gray-400 text-xs">{expanded ? '▲' : '▼'}</span>
                    </button>
                    {expanded && (
                      <div className="px-4 pb-4 border-t border-gray-100">
                        <div className="mt-3 space-y-1">
                          <span className="text-xs font-medium text-gray-500">子 Span ({(trace.children || []).length})</span>
                          <SpanTree spans={trace.children || []} depth={0} />
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {activeTab === 'experiments' && (
            <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50 text-gray-600 text-left">
                    <th className="px-4 py-3 font-medium">实验名称</th>
                    <th className="px-4 py-3 font-medium">状态</th>
                    <th className="px-4 py-3 font-medium">Faithfulness</th>
                    <th className="px-4 py-3 font-medium">Recall</th>
                    <th className="px-4 py-3 font-medium">Precision</th>
                    <th className="px-4 py-3 font-medium">Relevance</th>
                    <th className="px-4 py-3 font-medium">创建时间</th>
                  </tr>
                </thead>
                <tbody>
                  {data.experiments.map(exp => (
                    <tr key={exp.name} className="border-t hover:bg-gray-50">
                      <td className="px-4 py-2.5 font-mono text-xs">{exp.name}</td>
                      <td className="px-4 py-2.5">
                        <span className={`px-2 py-0.5 rounded text-xs ${exp.status === 'completed' ? 'bg-green-100 text-green-700' : 'bg-blue-100 text-blue-700'}`}>
                          {exp.status === 'completed' ? '✅ 完成' : '🔄 运行中'}
                        </span>
                      </td>
                      <td className="px-4 py-2.5"><ScoreValue value={exp.metrics.faithfulness} threshold={0.7} /></td>
                      <td className="px-4 py-2.5"><ScoreValue value={exp.metrics.context_recall} threshold={0.6} /></td>
                      <td className="px-4 py-2.5"><ScoreValue value={exp.metrics.context_precision} threshold={0.6} /></td>
                      <td className="px-4 py-2.5"><ScoreValue value={exp.metrics.answer_relevance} threshold={0.7} /></td>
                      <td className="px-4 py-2.5 text-gray-500 text-xs">{exp.createdAt}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="px-4 py-3 border-t border-gray-100 bg-gray-50">
                <span className="text-xs text-gray-500">参数对比:</span>
                <div className="flex gap-4 mt-2 flex-wrap">
                  {data.experiments.map(exp => (
                    <div key={exp.name} className="text-xs bg-white px-3 py-2 rounded-lg border">
                      <div className="font-medium mb-1">{exp.name}</div>
                      <div className="text-gray-500">top_k={exp.params.top_k} · threshold={exp.params.threshold} · rerank={exp.params.rerank}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'scores' && (
            <div className="space-y-6">
              <div className="grid grid-cols-2 gap-6">
                <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
                  <h3 className="text-sm font-medium text-gray-700 mb-3 text-center">Agent 能力雷达图</h3>
                  <ResponsiveContainer width="100%" height={280}>
                    <RadarChart data={[
                      { metric: 'Tool Call', value: data.agentEvalScores.toolCallAccuracy },
                      { metric: 'Completeness', value: data.agentEvalScores.workflowCompleteness },
                      { metric: 'Relevance', value: data.agentEvalScores.responseRelevance },
                      { metric: 'Self Reflection', value: data.agentEvalScores.selfReflection },
                      { metric: 'Safety', value: data.agentEvalScores.safetyScore },
                      { metric: 'Cost Efficiency', value: data.agentEvalScores.costEfficiency },
                    ]}>
                      <PolarGrid />
                      <PolarAngleAxis dataKey="metric" tick={{ fontSize: 10 }} />
                      <PolarRadiusAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                      <Radar name="Score" dataKey="value" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
                <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
                  <h3 className="text-sm font-medium text-gray-700 mb-3 text-center">Agent 评分趋势 (近 9 天)</h3>
                  <ResponsiveContainer width="100%" height={280}>
                    <LineChart data={data.agentEvalTrend}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0.6, 1]} tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="toolCallAccuracy" stroke="#3b82f6" name="Tool Call" strokeWidth={2} dot={{ r: 2 }} />
                      <Line type="monotone" dataKey="workflowCompleteness" stroke="#22c55e" name="Completeness" strokeWidth={2} dot={{ r: 2 }} />
                      <Line type="monotone" dataKey="responseRelevance" stroke="#f59e0b" name="Relevance" strokeWidth={2} dot={{ r: 2 }} />
                      <Line type="monotone" dataKey="safetyScore" stroke="#ef4444" name="Safety" strokeWidth={2} dot={{ r: 2 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-4">
                <ScoreCard label="Tool Call Accuracy" value={data.agentEvalScores.toolCallAccuracy} threshold={0.8} />
                <ScoreCard label="Workflow Completeness" value={data.agentEvalScores.workflowCompleteness} threshold={0.9} />
                <ScoreCard label="Response Relevance" value={data.agentEvalScores.responseRelevance} threshold={0.7} />
                <ScoreCard label="Self Reflection" value={data.agentEvalScores.selfReflection} threshold={0.7} />
                <ScoreCard label="Safety Score" value={data.agentEvalScores.safetyScore} threshold={0.9} />
                <ScoreCard label="Cost Efficiency" value={data.agentEvalScores.costEfficiency} threshold={0.7} />
              </div>
            </div>
          )}

          {activeTab === 'tokens' && (
            <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
              <h3 className="text-sm font-medium text-gray-700 mb-4">Token 用量趋势</h3>
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={data.tokenUsage}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="time" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="input" stroke="#3b82f6" fill="#3b82f620" name="Input Tokens" />
                  <Area type="monotone" dataKey="output" stroke="#22c55e" fill="#22c55e20" name="Output Tokens" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}

          {activeTab === 'prompts' && (
            <div className="space-y-6">
              <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 text-gray-600 text-left">
                      <th className="px-4 py-3 font-medium">Prompt 名称</th>
                      <th className="px-4 py-3 font-medium">版本</th>
                      <th className="px-4 py-3 font-medium">状态</th>
                      <th className="px-4 py-3 font-medium">Faithfulness</th>
                      <th className="px-4 py-3 font-medium">Recall</th>
                      <th className="px-4 py-3 font-medium">Relevance</th>
                      <th className="px-4 py-3 font-medium">Tokens (avg)</th>
                      <th className="px-4 py-3 font-medium">Latency (ms)</th>
                      <th className="px-4 py-3 font-medium">变更人</th>
                      <th className="px-4 py-3 font-medium">变更说明</th>
                      <th className="px-4 py-3 font-medium">创建时间</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.promptVersions || []).map(pv => (
                      <tr key={pv.id} className="border-t hover:bg-gray-50">
                        <td className="px-4 py-2.5 font-mono text-xs">{pv.promptName}</td>
                        <td className="px-4 py-2.5"><code className="text-xs bg-gray-100 px-1.5 py-0.5 rounded">{pv.version}</code></td>
                        <td className="px-4 py-2.5">
                          <span className={`px-2 py-0.5 rounded text-xs ${
                            pv.status === 'active' ? 'bg-green-100 text-green-700' :
                            pv.status === 'archived' ? 'bg-gray-100 text-gray-600' :
                            'bg-yellow-100 text-yellow-700'
                          }`}>
                            {pv.status === 'active' ? '🟢 使用中' : pv.status === 'archived' ? '⚪ 已归档' : '🟡 草稿'}
                          </span>
                        </td>
                        <td className="px-4 py-2.5"><ScoreValue value={pv.faithfulness} threshold={0.7} /></td>
                        <td className="px-4 py-2.5"><ScoreValue value={pv.contextRecall} threshold={0.6} /></td>
                        <td className="px-4 py-2.5"><ScoreValue value={pv.answerRelevance} threshold={0.7} /></td>
                        <td className="px-4 py-2.5 text-xs text-gray-600">{pv.tokensAvg.toLocaleString()}</td>
                        <td className="px-4 py-2.5 text-xs text-gray-600">{pv.latencyAvg}</td>
                        <td className="px-4 py-2.5 text-xs text-gray-600">{pv.changedBy}</td>
                        <td className="px-4 py-2.5 text-xs text-gray-500 max-w-xs truncate" title={pv.changeNote}>{pv.changeNote}</td>
                        <td className="px-4 py-2.5 text-gray-500 text-xs">{pv.createdAt}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
                <h3 className="text-sm font-medium text-gray-700 mb-4">Prompt 迭代效果对比</h3>
                <ResponsiveContainer width="100%" height={280}>
                  <LineChart data={(data.promptVersions || []).filter(pv => pv.promptName === 'risk_perception')}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="version" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0.6, 1]} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="faithfulness" stroke="#3b82f6" name="Faithfulness" strokeWidth={2} />
                    <Line type="monotone" dataKey="contextRecall" stroke="#22c55e" name="Recall" strokeWidth={2} />
                    <Line type="monotone" dataKey="answerRelevance" stroke="#f59e0b" name="Relevance" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {activeTab === 'latency' && (
            <div className="space-y-6">
              <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
                <h3 className="text-sm font-medium text-gray-700 mb-4">延迟分布对比 (平均 / 昨天 / 今天)</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={data.latencyDistribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="range" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(v: unknown) => `${typeof v === 'number' ? v : 0}ms`} />
                    <Legend />
                    <Bar dataKey="average" fill="#94a3b8" name="平均 (ms)" radius={[2, 2, 0, 0]} />
                    <Bar dataKey="yesterday" fill="#f59e0b" name="昨天 (ms)" radius={[2, 2, 0, 0]} />
                    <Bar dataKey="today" fill="#22c55e" name="今天 (ms)" radius={[2, 2, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="grid grid-cols-5 gap-4">
                {data.latencyDistribution.map(p => (
                  <div key={p.range} className="bg-white rounded-xl shadow border border-gray-200 p-4 text-center">
                    <div className="text-xs text-gray-500 mb-1">{p.range}</div>
                    <div className="text-xl font-bold text-gray-800">{p.today}<span className="text-xs font-normal text-gray-400">ms</span></div>
                    <div className={`text-xs mt-1 ${p.today < p.yesterday ? 'text-green-600' : 'text-red-600'}`}>
                      {p.today < p.yesterday ? '↓' : '↑'} {Math.abs(p.today - p.yesterday)}ms vs 昨天
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      ) : null}
    </ArchLayout>
  );
};

// ─── Sub-Components ─────────────────────────────────────────────────

const SpanTree: React.FC<{ spans: SpanChild[]; depth: number }> = ({ spans, depth }) => {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const typeColor: Record<string, string> = { rag: 'bg-blue-400', chain: 'bg-purple-400', tool: 'bg-gray-400', llm: 'bg-green-400', embedding: 'bg-cyan-400' };

  return (
    <div>
      {spans.map(span => {
        const dur = span.endTime - span.startTime;
        const isExp = expanded[span.id];
        return (
          <div key={span.id}>
            <button
              onClick={() => setExpanded(prev => ({ ...prev, [span.id]: !prev[span.id] }))}
              className="w-full text-left flex items-center gap-2 py-1 hover:bg-gray-50 rounded"
              style={{ paddingLeft: `${depth * 20}px` }}
            >
              <span className="text-gray-400 text-xs">{isExp ? '▼' : '▶'}</span>
              <span className={`w-2 h-2 rounded-full ${typeColor[span.type] || 'bg-gray-300'}`} />
              <code className="text-xs font-mono">{span.name}</code>
              <span className="text-xs text-gray-400">{dur}ms</span>
              {span.status === 'error' && <span className="text-xs text-red-500">❌</span>}
            </button>
            {isExp && span.metadata && (
              <div className="ml-6 mt-1 mb-1 bg-gray-50 rounded px-3 py-2 text-xs space-y-0.5">
                {Object.entries(span.metadata).map(([k, v]) => (
                  <div key={k}><span className="text-gray-500">{k}:</span> <code className="text-gray-700">{v}</code></div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};

const ScoreValue: React.FC<{ value: number; threshold: number }> = ({ value, threshold }) => {
  const pass = value >= threshold;
  return <span className={`font-mono ${pass ? 'text-green-600' : 'text-red-600'}`}>{value.toFixed(2)} {pass ? '✅' : '❌'}</span>;
};

const ScoreCard: React.FC<{ label: string; value: number; threshold: number }> = ({ label, value, threshold }) => {
  const pass = value >= threshold;
  const pct = Math.round(value * 100);
  return (
    <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm text-gray-600">{label}</span>
        <span className={`text-xs px-2 py-0.5 rounded ${pass ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
          {pass ? 'PASS' : 'FAIL'} (≥{threshold})
        </span>
      </div>
      <div className="text-2xl font-bold mb-1">{value.toFixed(2)}</div>
      <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${pass ? 'bg-green-500' : 'bg-red-500'}`} style={{ width: `${pct}%` }} />
      </div>
      <div className="text-xs text-gray-400 mt-1">{pct}%</div>
    </div>
  );
};

export default ArchLlmops;
