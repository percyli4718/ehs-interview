import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import ArchLayout from '../components/ArchLayout';

// ==================== Mock Data ====================

interface PromptVersion {
  version: string;
  score: number;
  decision: 'KEEP' | 'DISCARD';
  mutation: string;
  description: string;
}

const promptVersions: PromptVersion[] = [
  { version: '1.0', score: 0.65, decision: 'KEEP', mutation: '初始版本', description: '基础系统提示' },
  { version: '1.1', score: 0.72, decision: 'KEEP', mutation: '变异 A', description: '增加角色定义' },
  { version: '1.2', score: 0.58, decision: 'DISCARD', mutation: '变异 B', description: '过于冗长' },
  { version: '1.3', score: 0.61, decision: 'DISCARD', mutation: '变异 C', description: '格式不规范' },
  { version: '1.4', score: 0.69, decision: 'DISCARD', mutation: '变异 D', description: '缺少示例' },
  { version: '2.0', score: 0.78, decision: 'KEEP', mutation: '基于 1.1 变异', description: '结构化输出格式' },
  { version: '2.1', score: 0.81, decision: 'KEEP', mutation: '变异 C', description: '添加 CoT 推理链' },
  { version: '2.2', score: 0.79, decision: 'DISCARD', mutation: '变异 D', description: '约束过度' },
  { version: '3.0', score: 0.85, decision: 'KEEP', mutation: '基于 2.1 变异', description: '最终优化版本' },
];

const optimizationRounds = [
  { round: '1', score: 0.65, bestScore: 0.65, mutations: 3, kept: 1 },
  { round: '2', score: 0.72, bestScore: 0.72, mutations: 2, kept: 1 },
  { round: '3', score: 0.69, bestScore: 0.72, mutations: 4, kept: 0 },
  { round: '4', score: 0.78, bestScore: 0.78, mutations: 3, kept: 1 },
  { round: '5', score: 0.81, bestScore: 0.81, mutations: 2, kept: 1 },
  { round: '6', score: 0.85, bestScore: 0.85, mutations: 2, kept: 1 },
];

const optimizationMetrics = {
  initialScore: 0.65,
  bestScore: 0.85,
  improvement: '+30.8%',
  totalRounds: 12,
  keepRate: '33%',
  keptCount: '4/12',
  totalTime: '2 小时 15 分钟',
  mutationsTotal: 16,
  evalCost: '$2.30',
};

const beforePrompt = `你是一个安全巡检助手。
请根据用户的描述，生成安全检查报告。
报告需要包含发现的隐患和建议。
用中文回答。`;

const afterPrompt = `# 角色定义
你是 EHS 智能安保系统的资深安全巡检专家，拥有 15 年+ 工业安全评估经验。

# 任务
根据用户提供的场景描述，生成结构化安全巡检报告。

# 输出格式
\`\`\`json
{
  "riskLevel": "HIGH|MEDIUM|LOW",
  "hazards": [
    {"type": "...", "location": "...", "severity": 1-10, "description": "..."}
  ],
  "recommendations": [
    {"priority": "P0|P1|P2", "action": "...", "timeline": "..."}
  ],
  "complianceCheck": {
    "standard": "GB 30871-2022",
    "items": ["...", "..."]
  }
}
\`\`\`

# 推理步骤 (Chain of Thought)
1. 识别场景中的关键要素（人员、设备、环境）
2. 对照 GB 30871-2022 标准逐一排查
3. 评估每个隐患的严重程度（1-10）
4. 按优先级排序生成建议

# 约束
- 隐患数量不超过 10 条
- 严重程度 >= 7 必须标记为 HIGH
- 所有建议必须包含可执行的行动项和时间线
- 禁止编造不存在的法规或标准`;

// ==================== Components ====================

const StepArrow: React.FC<{ step: number; icon: string; label: string; color: string; description: string }> = ({ step, icon, label, color, description }) => (
  <div className="flex flex-col items-center">
    <div className={`w-16 h-16 rounded-2xl ${color} flex flex-col items-center justify-center shadow-lg`}>
      <span className="text-2xl">{icon}</span>
      <span className="text-xs font-bold text-white mt-0.5">#{step}</span>
    </div>
    <div className="text-sm font-semibold text-gray-700 mt-2">{label}</div>
    <div className="text-xs text-gray-400 mt-0.5 text-center max-w-[100px]">{description}</div>
  </div>
);

const ArrowIcon: React.FC = () => (
  <div className="flex items-center text-gray-300">
    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
    </svg>
  </div>
);

const MetricCard: React.FC<{ label: string; value: string; highlight?: boolean; sub?: string }> = ({ label, value, highlight, sub }) => (
  <div className={`rounded-xl border p-4 ${highlight ? 'bg-gradient-to-br from-blue-50 to-indigo-50 border-blue-200' : 'bg-white border-gray-200'}`}>
    <div className="text-xs text-gray-500 mb-1">{label}</div>
    <div className={`text-2xl font-bold ${highlight ? 'text-blue-700' : 'text-gray-800'}`}>{value}</div>
    {sub && <div className="text-xs text-gray-400 mt-1">{sub}</div>}
  </div>
);

const ArchPromptEvolution: React.FC = () => {
  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">Prompt 自进化 (AutoResearch)</h1>
        <p className="text-gray-500 text-sm mt-1">参考 Karpathy autoResearch — 通过自动化评估和优化循环持续改进 Prompt</p>
      </div>

      {/* ==================== AutoResearch 循环流程 ==================== */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-6 mb-6">
        <h3 className="text-sm font-medium text-gray-700 mb-4">AutoResearch 优化循环</h3>
        <div className="flex items-center justify-between flex-wrap gap-3">
          <StepArrow step={0} icon="📝" label="初始 Prompt" color="bg-gray-500" description="基础提示模板" />
          <ArrowIcon />
          <StepArrow step={1} icon="🧬" label="Mutate (变异)" color="bg-purple-500" description="生成多个变体" />
          <ArrowIcon />
          <StepArrow step={2} icon="🔍" label="Verify (验证)" color="bg-amber-500" description="自动化评估打分" />
          <ArrowIcon />
          <StepArrow step={3} icon="⚖️" label="Keep/Discard" color="bg-blue-500" description="保留最优版本" />
          <ArrowIcon />
          <StepArrow step={4} icon="🏆" label="最优 Prompt" color="bg-green-500" description="进入下一轮" />
        </div>
        <div className="mt-4 text-xs text-gray-400 text-center">
          每轮从当前最优 Prompt 出发 → 生成 N 个变异 → 用评估集自动打分 → 保留最高分 → 循环直到收敛
        </div>
      </div>

      {/* ==================== 优化指标面板 ==================== */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
        <MetricCard label="初始分数" value={optimizationMetrics.initialScore.toFixed(2)} sub="版本 1.0" />
        <MetricCard label="最优分数" value={optimizationMetrics.bestScore.toFixed(2)} highlight sub="版本 3.0" />
        <MetricCard label="提升幅度" value={optimizationMetrics.improvement} highlight />
        <MetricCard label="优化轮数" value={optimizationMetrics.totalRounds.toString()} sub={`变异 ${optimizationMetrics.mutationsTotal} 次`} />
        <MetricCard label="保留率" value={optimizationMetrics.keepRate} sub={`共 ${optimizationMetrics.keptCount} 被保留`} />
        <MetricCard label="总耗时" value={optimizationMetrics.totalTime} />
        <MetricCard label="评估成本" value={optimizationMetrics.evalCost} sub="API 调用费用" />
        <div className="rounded-xl border bg-gradient-to-br from-green-50 to-emerald-50 border-green-200 p-4">
          <div className="text-xs text-gray-500 mb-1">收敛状态</div>
          <div className="text-lg font-bold text-green-700 flex items-center gap-1">
            <span className="text-xl">🟢</span> 已收敛
          </div>
          <div className="text-xs text-gray-400 mt-1">连续 3 轮无提升</div>
        </div>
      </div>

      {/* ==================== 优化趋势图 ==================== */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
        <h3 className="text-sm font-medium text-gray-700 mb-4">分数趋势 (每轮最优分)</h3>
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={optimizationRounds}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis dataKey="round" tick={{ fontSize: 12 }} label={{ value: '优化轮次', position: 'insideBottom', offset: -5, fontSize: 12 }} />
            <YAxis domain={[0.5, 0.9]} tick={{ fontSize: 11 }} tickFormatter={v => v.toFixed(2)} />
            <Tooltip formatter={(v: unknown) => (typeof v === 'number' ? v.toFixed(2) : String(v))} />
            <Line type="monotone" dataKey="score" stroke="#3b82f6" strokeWidth={2} dot={{ r: 4 }} name="当前轮分数" />
            <Line type="monotone" dataKey="bestScore" stroke="#22c55e" strokeWidth={2} dot={{ r: 4 }} strokeDasharray="5 5" name="历史最优" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* ==================== Prompt 版本演化树 ==================== */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-6">
        <div className="px-4 py-3 border-b border-gray-200">
          <span className="text-sm font-medium text-gray-700">Prompt 版本演化历史</span>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-600 text-left">
              <th className="px-4 py-3 font-medium">版本</th>
              <th className="px-4 py-3 font-medium">变异来源</th>
              <th className="px-4 py-3 font-medium">描述</th>
              <th className="px-4 py-3 font-medium text-center">分数</th>
              <th className="px-4 py-3 font-medium text-center">分数条</th>
              <th className="px-4 py-3 font-medium text-center">决策</th>
            </tr>
          </thead>
          <tbody>
            {promptVersions.map((v) => (
              <tr key={v.version} className={`border-t hover:bg-gray-50 ${v.decision === 'KEEP' && v.version === '3.0' ? 'bg-green-50/30' : ''}`}>
                <td className="px-4 py-2.5">
                  <span className={`font-mono text-xs font-bold ${v.decision === 'KEEP' ? 'text-green-700' : 'text-red-600'}`}>
                    v{v.version}
                  </span>
                </td>
                <td className="px-4 py-2.5 text-xs text-gray-500">{v.mutation}</td>
                <td className="px-4 py-2.5 text-xs">{v.description}</td>
                <td className="px-4 py-2.5 text-center">
                  <span className={`font-mono text-sm font-semibold ${v.decision === 'KEEP' ? 'text-green-600' : 'text-red-500'}`}>
                    {v.score.toFixed(2)}
                  </span>
                </td>
                <td className="px-4 py-2.5">
                  <div className="w-full bg-gray-200 rounded-full h-2 max-w-[120px] mx-auto">
                    <div
                      className={`h-2 rounded-full ${v.decision === 'KEEP' ? 'bg-green-500' : 'bg-red-400'}`}
                      style={{ width: `${v.score * 100}%` }}
                    />
                  </div>
                </td>
                <td className="px-4 py-2.5 text-center">
                  <span className={`inline-flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-full ${
                    v.decision === 'KEEP'
                      ? 'bg-green-100 text-green-700'
                      : 'bg-red-100 text-red-600'
                  }`}>
                    {v.decision === 'KEEP' ? '✅ KEEP' : '❌ DISCARD'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* ==================== Prompt 内容对比 ==================== */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-6">
        <div className="px-4 py-3 border-b border-gray-200">
          <span className="text-sm font-medium text-gray-700">Prompt 内容对比 (优化前 vs 优化后)</span>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 divide-y lg:divide-y-0 lg:divide-x divide-gray-200">
          {/* Before */}
          <div className="p-4 bg-red-50/30">
            <div className="flex items-center gap-2 mb-3">
              <span className="text-xs font-semibold text-red-600 bg-red-100 px-2 py-0.5 rounded">优化前 v1.0</span>
              <span className="text-xs text-gray-400">score=0.65</span>
            </div>
            <pre className="text-xs text-gray-700 whitespace-pre-wrap font-mono bg-white rounded-lg p-3 border border-red-100 leading-relaxed">
              {beforePrompt}
            </pre>
          </div>
          {/* After */}
          <div className="p-4 bg-green-50/30">
            <div className="flex items-center gap-2 mb-3">
              <span className="text-xs font-semibold text-green-600 bg-green-100 px-2 py-0.5 rounded">优化后 v3.0</span>
              <span className="text-xs text-gray-400">score=0.85</span>
            </div>
            <pre className="text-xs text-gray-700 whitespace-pre-wrap font-mono bg-white rounded-lg p-3 border border-green-100 leading-relaxed">
              {afterPrompt}
            </pre>
          </div>
        </div>
      </div>

      {/* ==================== 关键改进点 ==================== */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
        <h3 className="text-sm font-medium text-gray-700 mb-3">自动优化发现的关键改进点</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {[
            { icon: '🎯', title: '角色定义', impact: '+7%', desc: '明确专家角色和经验背景，减少模糊输出' },
            { icon: '📐', title: '结构化输出', impact: '+6%', desc: '使用 JSON Schema 约束输出格式，提升可用性' },
            { icon: '🔗', title: 'CoT 推理链', impact: '+3%', desc: '分步推理流程，降低幻觉率' },
            { icon: '📋', title: '法规引用', impact: '+4%', desc: '明确引用 GB 标准，增强合规性' },
            { icon: '🚫', title: '约束条件', impact: '+3%', desc: '添加边界约束，防止越界输出' },
            { icon: '⚡', title: '优先级排序', impact: '+2%', desc: 'P0/P1/P2 分级，提升报告可操作性' },
          ].map(item => (
            <div key={item.title} className="flex items-start gap-3 p-3 rounded-lg border border-gray-100 hover:bg-gray-50">
              <span className="text-xl mt-0.5">{item.icon}</span>
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-gray-700">{item.title}</span>
                  <span className="text-xs font-bold text-green-600 bg-green-50 px-1.5 py-0.5 rounded">{item.impact}</span>
                </div>
                <div className="text-xs text-gray-400 mt-0.5">{item.desc}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </ArchLayout>
  );
};

export default ArchPromptEvolution;
