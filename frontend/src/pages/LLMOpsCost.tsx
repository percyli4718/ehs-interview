import React from 'react';
import {
  AreaChart, Area, Line, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts';
import ArchLayout from '../components/ArchLayout';

// ─── Type Definitions ───────────────────────────────────────────────

interface TraceStep {
  step: string;
  latency: number;
  tokens: number;
  cost: number;
  icon: string;
}

interface ScenarioPie {
  name: string;
  value: number;
  color: string;
}

// ─── Mock Data ──────────────────────────────────────────────────────

const summaryCards = [
  { title: '本月总成本', value: '¥1,247.50', icon: '💰', trend: '-12.3% vs 上月', trendUp: false },
  { title: '总 Token 消耗', value: '4.8M', icon: '🔤', trend: '+23.1% vs 上月', trendUp: true },
  { title: '平均每请求成本', value: '¥0.032', icon: '📊', trend: '-8.5% vs 上月', trendUp: false },
  { title: 'AI ROI', value: '1,383%', icon: '📈', trend: '人工成本节省 ¥17,252', trendUp: true },
];

const costTrend = Array.from({ length: 30 }, (_, i) => ({
  day: `${i + 1}日`,
  cost: parseFloat((30 + Math.random() * 20).toFixed(2)),
  tokens: Math.round(100 + Math.random() * 80),
}));

const modelUsage = [
  { model: 'Qwen-Plus', inputTokens: 1800000, outputTokens: 900000, cost: 450 },
  { model: 'GPT-4o', inputTokens: 800000, outputTokens: 400000, cost: 520 },
  { model: 'Claude Sonnet', inputTokens: 600000, outputTokens: 350000, cost: 277.50 },
];

const scenarioData: ScenarioPie[] = [
  { name: 'RAG 检索', value: 45, color: '#3b82f6' },
  { name: 'Agent 决策', value: 30, color: '#22c55e' },
  { name: '多模态分析', value: 15, color: '#f59e0b' },
  { name: '报告生成', value: 10, color: '#8b5cf6' },
];

const traceChain: TraceStep[] = [
  { step: '意图识别', latency: 120, tokens: 250, cost: 0.003, icon: '🎯' },
  { step: 'RAG 检索', latency: 2800, tokens: 1200, cost: 0.012, icon: '🔍' },
  { step: '上下文构建', latency: 50, tokens: 800, cost: 0.001, icon: '🧱' },
  { step: 'LLM 生成', latency: 3200, tokens: 450, cost: 0.018, icon: '✍️' },
  { step: '响应返回', latency: 100, tokens: 0, cost: 0, icon: '📤' },
];

const roiData = [
  { metric: '处理事件数/月', llm: '1,000', human: '1,000' },
  { metric: '单位成本/事件', llm: '¥1.25', human: '¥18.50' },
  { metric: '总成本/月', llm: '¥1,247.50', human: '¥18,500' },
  { metric: '响应时间 (avg)', llm: '6.2s', human: '45min' },
  { metric: '准确率', llm: '94.2%', human: '89.5%' },
  { metric: '月度节省', llm: '—', human: '¥17,252.50' },
];

// ─── Main Component ─────────────────────────────────────────────────

const LLMOpsCost: React.FC = () => {
  const totalTraceLatency = traceChain.reduce((sum, s) => sum + s.latency, 0);
  const totalTraceCost = traceChain.reduce((sum, s) => sum + s.cost, 0);
  const totalTraceTokens = traceChain.reduce((sum, s) => sum + s.tokens, 0);

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">LLMOps 成本与 ROI</h1>
        <p className="text-gray-500 text-sm mt-1">LLM 调用成本分析 · Token 消耗统计 · ROI 评估 · Trace 链路追踪</p>
      </div>

      {/* Section 1: Summary Cards */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        {summaryCards.map((card) => (
          <div
            key={card.title}
            className="bg-white rounded-xl shadow border border-gray-200 p-4 hover:shadow-lg transition-shadow"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm text-gray-500">{card.title}</span>
              <span className="text-xl">{card.icon}</span>
            </div>
            <div className="text-2xl font-bold text-gray-800 mb-1">{card.value}</div>
            <div
              className={`text-xs font-medium ${
                card.trendUp && card.title !== '总 Token 消耗'
                  ? 'text-green-600'
                  : card.trendUp && card.title === '总 Token 消耗'
                  ? 'text-blue-600'
                  : 'text-green-600'
              }`}
            >
              {card.trend}
            </div>
          </div>
        ))}
      </div>

      {/* Section 2: Cost Trend Chart */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
        <h3 className="text-sm font-medium text-gray-700 mb-4">30 天 LLM 成本趋势</h3>
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={costTrend}>
            <defs>
              <linearGradient id="costGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis dataKey="day" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip />
            <Legend />
            <Area
              type="monotone"
              dataKey="cost"
              stroke="#3b82f6"
              fill="url(#costGradient)"
              name="成本 (¥)"
              strokeWidth={2}
            />
            <Line
              type="monotone"
              dataKey="tokens"
              stroke="#22c55e"
              name="Token (K)"
              strokeWidth={2}
              dot={{ r: 1.5 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Section 3: Token Consumption by Model */}
      <div className="grid grid-cols-2 gap-6 mb-6">
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-4">各模型 Token 消耗</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={modelUsage}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="model" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip
                formatter={(value: unknown) => `${Number(value).toLocaleString()} tokens`}
              />
              <Legend />
              <Bar dataKey="inputTokens" stackId="a" fill="#3b82f6" name="Input Tokens" radius={[0, 0, 0, 0]} />
              <Bar dataKey="outputTokens" stackId="a" fill="#22c55e" name="Output Tokens" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Section 4: Cost by Scenario (PieChart) */}
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-4">成本按场景分布</h3>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie
                data={scenarioData}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={100}
                paddingAngle={3}
                dataKey="value"
                label={({ name, value }) => `${name} ${value}%`}
                labelLine={false}
              >
                {scenarioData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip formatter={(value: unknown) => `${value}%`} />
            </PieChart>
          </ResponsiveContainer>
          <div className="flex justify-center gap-4 mt-2 text-xs">
            {scenarioData.map((item) => (
              <div key={item.name} className="flex items-center gap-1">
                <span
                  className="w-2.5 h-2.5 rounded-full inline-block"
                  style={{ backgroundColor: item.color }}
                />
                <span className="text-gray-600">{item.name}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Section 5: ROI Analysis Table */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-6">
        <div className="px-4 py-3 bg-gradient-to-r from-blue-50 to-green-50 border-b border-gray-200">
          <h3 className="text-sm font-medium text-gray-700">ROI 分析：LLM vs 人工</h3>
          <p className="text-xs text-gray-500 mt-0.5">基于 1000 个事件/月的处理能力对比</p>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-600 text-left">
              <th className="px-4 py-3 font-medium">指标</th>
              <th className="px-4 py-3 font-medium text-blue-700">LLM 自动化</th>
              <th className="px-4 py-3 font-medium text-gray-700">人工处理</th>
              <th className="px-4 py-3 font-medium text-green-700">差异</th>
            </tr>
          </thead>
          <tbody>
            {roiData.map((row) => (
              <tr key={row.metric} className="border-t hover:bg-gray-50">
                <td className="px-4 py-2.5 font-medium text-gray-700">{row.metric}</td>
                <td className="px-4 py-2.5 text-blue-600 font-mono text-xs">{row.llm}</td>
                <td className="px-4 py-2.5 text-gray-600 font-mono text-xs">{row.human}</td>
                <td className="px-4 py-2.5">
                  {row.metric === '月度节省' ? (
                    <span className="text-green-600 font-semibold text-xs">节省 93.3%</span>
                  ) : row.metric === '处理事件数/月' ? (
                    <span className="text-gray-400 text-xs">持平</span>
                  ) : row.metric === '响应时间 (avg)' ? (
                    <span className="text-green-600 text-xs">快 433x</span>
                  ) : row.metric === '准确率' ? (
                    <span className="text-green-600 text-xs">+4.7%</span>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-4 py-3 bg-green-50 border-t border-green-200">
          <div className="flex items-center justify-between">
            <div>
              <span className="text-sm font-medium text-green-800">月度节省</span>
              <span className="text-xs text-green-600 ml-2">LLM 成本仅为人工的 6.7%</span>
            </div>
            <div className="text-right">
              <div className="text-xl font-bold text-green-700">¥17,252.50</div>
              <div className="text-xs text-green-600">ROI = 1,383%</div>
            </div>
          </div>
        </div>
      </div>

      {/* Section 6: Trace Chain Visualization */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
        <h3 className="text-sm font-medium text-gray-700 mb-4">Trace 链路追踪 (单次请求样本)</h3>

        {/* Chain Flow */}
        <div className="flex items-center gap-2 mb-4 overflow-x-auto pb-2">
          {traceChain.map((step, idx) => (
            <React.Fragment key={step.step}>
              <div className="bg-gray-50 rounded-lg border border-gray-200 px-4 py-3 min-w-[140px] shrink-0 hover:border-blue-300 transition-colors">
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="text-sm">{step.icon}</span>
                  <span className="text-xs font-semibold text-gray-700">{step.step}</span>
                </div>
                <div className="space-y-0.5 text-xs text-gray-500">
                  <div>⏱️ {step.latency}ms</div>
                  {step.tokens > 0 && <div>🔤 {step.tokens} tokens</div>}
                  <div className="font-medium text-gray-700">¥{step.cost.toFixed(3)}</div>
                </div>
              </div>
              {idx < traceChain.length - 1 && (
                <svg className="w-5 h-5 text-gray-300 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
              )}
            </React.Fragment>
          ))}
        </div>

        {/* Chain Summary */}
        <div className="grid grid-cols-3 gap-4">
          <div className="bg-blue-50 rounded-lg px-4 py-3 text-center">
            <div className="text-xs text-blue-600 mb-1">总延迟</div>
            <div className="text-lg font-bold text-blue-700">{totalTraceLatency}ms</div>
          </div>
          <div className="bg-green-50 rounded-lg px-4 py-3 text-center">
            <div className="text-xs text-green-600 mb-1">总 Token</div>
            <div className="text-lg font-bold text-green-700">{totalTraceTokens.toLocaleString()}</div>
          </div>
          <div className="bg-purple-50 rounded-lg px-4 py-3 text-center">
            <div className="text-xs text-purple-600 mb-1">总成本</div>
            <div className="text-lg font-bold text-purple-700">¥{totalTraceCost.toFixed(3)}</div>
          </div>
        </div>
      </div>

      {/* Cost Breakdown by Model Table */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
        <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
          <h3 className="text-sm font-medium text-gray-700">模型成本明细</h3>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-600 text-left">
              <th className="px-4 py-3 font-medium">模型</th>
              <th className="px-4 py-3 font-medium text-right">Input Tokens</th>
              <th className="px-4 py-3 font-medium text-right">Output Tokens</th>
              <th className="px-4 py-3 font-medium text-right">总 Tokens</th>
              <th className="px-4 py-3 font-medium text-right">成本 (¥)</th>
              <th className="px-4 py-3 font-medium text-right">占比</th>
            </tr>
          </thead>
          <tbody>
            {(() => {
              const totalCost = modelUsage.reduce((s, m) => s + m.cost, 0);
              return modelUsage.map((m) => {
                const totalTokens = m.inputTokens + m.outputTokens;
                const pct = ((m.cost / totalCost) * 100).toFixed(1);
                return (
                  <tr key={m.model} className="border-t hover:bg-gray-50">
                    <td className="px-4 py-2.5 font-mono text-xs font-medium">{m.model}</td>
                    <td className="px-4 py-2.5 text-right text-xs text-gray-600">{m.inputTokens.toLocaleString()}</td>
                    <td className="px-4 py-2.5 text-right text-xs text-gray-600">{m.outputTokens.toLocaleString()}</td>
                    <td className="px-4 py-2.5 text-right text-xs text-gray-600">{totalTokens.toLocaleString()}</td>
                    <td className="px-4 py-2.5 text-right text-xs font-medium text-gray-700">¥{m.cost.toFixed(2)}</td>
                    <td className="px-4 py-2.5 text-right">
                      <span className="text-xs bg-blue-50 text-blue-700 px-2 py-0.5 rounded-full">{pct}%</span>
                    </td>
                  </tr>
                );
              });
            })()}
          </tbody>
          <tfoot>
            <tr className="border-t bg-gray-50 font-semibold">
              <td className="px-4 py-2.5 text-xs">合计</td>
              <td className="px-4 py-2.5 text-right text-xs">
                {modelUsage.reduce((s, m) => s + m.inputTokens, 0).toLocaleString()}
              </td>
              <td className="px-4 py-2.5 text-right text-xs">
                {modelUsage.reduce((s, m) => s + m.outputTokens, 0).toLocaleString()}
              </td>
              <td className="px-4 py-2.5 text-right text-xs">
                {modelUsage.reduce((s, m) => s + m.inputTokens + m.outputTokens, 0).toLocaleString()}
              </td>
              <td className="px-4 py-2.5 text-right text-xs">
                ¥{modelUsage.reduce((s, m) => s + m.cost, 0).toFixed(2)}
              </td>
              <td className="px-4 py-2.5 text-right text-xs">100%</td>
            </tr>
          </tfoot>
        </table>
      </div>
    </ArchLayout>
  );
};

export default LLMOpsCost;
