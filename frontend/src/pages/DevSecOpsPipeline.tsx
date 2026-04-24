import React from 'react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts';
import ArchLayout from '../components/ArchLayout';

// ─── Type Definitions ───────────────────────────────────────────────

interface CIJob {
  name: string;
  status: 'success' | 'failure' | 'running';
  duration: string;
  lastRun: string;
  metrics?: string;
}

interface CDStatus {
  appName: string;
  syncStatus: string;
  healthStatus: string;
  lastSync: string;
  revision: string;
  namespace: string;
}

interface VulnData {
  critical: number;
  high: number;
  medium: number;
  low: number;
}

interface VulnTrendPoint {
  day: string;
  critical: number;
  high: number;
  medium: number;
  low: number;
}

interface RagasTrendPoint {
  run: string;
  faithfulness: number;
  answerRelevancy: number;
  contextRecall: number;
}

// ─── Mock Data ──────────────────────────────────────────────────────

const ciJobs: CIJob[] = [
  { name: '单元测试', status: 'success', duration: '2m 15s', lastRun: '2小时前' },
  { name: 'Ragas 评估', status: 'success', duration: '1m 45s', lastRun: '2小时前', metrics: 'Faithfulness: 0.88' },
  { name: 'Agent 评估', status: 'success', duration: '1m 30s', lastRun: '2小时前', metrics: 'Pass: 87.5%' },
  { name: '安全扫描', status: 'success', duration: '0m 45s', lastRun: '2小时前', metrics: '0 CRITICAL, 2 LOW' },
  { name: '质量门禁', status: 'success', duration: '0m 10s', lastRun: '2小时前' },
  { name: '构建镜像', status: 'success', duration: '3m 20s', lastRun: '2小时前', metrics: '3 images pushed' },
];

const cdStatus: CDStatus = {
  appName: 'ehs',
  syncStatus: 'Synced',
  healthStatus: 'Healthy',
  lastSync: '2小时前',
  revision: '8952259',
  namespace: 'ehs',
};

const vulnData: VulnData = {
  critical: 0,
  high: 0,
  medium: 2,
  low: 5,
};

const vulnTrend: VulnTrendPoint[] = [
  { day: 'Day 1', critical: 1, high: 3, medium: 5, low: 8 },
  { day: 'Day 2', critical: 0, high: 2, medium: 4, low: 7 },
  { day: 'Day 3', critical: 0, high: 1, medium: 3, low: 6 },
  { day: 'Day 4', critical: 0, high: 1, medium: 2, low: 5 },
  { day: 'Day 5', critical: 0, high: 0, medium: 3, low: 6 },
  { day: 'Day 6', critical: 0, high: 0, medium: 2, low: 5 },
  { day: 'Day 7', critical: 0, high: 0, medium: 2, low: 5 },
];

const ragasTrend: RagasTrendPoint[] = [
  { run: 'Run 1', faithfulness: 0.82, answerRelevancy: 0.75, contextRecall: 0.68 },
  { run: 'Run 2', faithfulness: 0.85, answerRelevancy: 0.78, contextRecall: 0.70 },
  { run: 'Run 3', faithfulness: 0.88, answerRelevancy: 0.80, contextRecall: 0.72 },
  { run: 'Run 4', faithfulness: 0.86, answerRelevancy: 0.77, contextRecall: 0.69 },
  { run: 'Run 5', faithfulness: 0.88, answerRelevancy: 0.82, contextRecall: 0.73 },
  { run: 'Run 6', faithfulness: 0.87, answerRelevancy: 0.79, contextRecall: 0.71 },
  { run: 'Run 7', faithfulness: 0.88, answerRelevancy: 0.81, contextRecall: 0.72 },
];

// ─── Sub-Components ─────────────────────────────────────────────────

const StatusIcon: React.FC<{ status: 'success' | 'failure' | 'running' }> = ({ status }) => (
  <span className="text-lg">
    {status === 'success' ? '✅' : status === 'failure' ? '❌' : '⏳'}
  </span>
);

const StatusBadge: React.FC<{ status: string; variant?: 'sync' | 'health' }> = ({ status, variant }) => {
  const isGood = (variant === 'sync' && status === 'Synced') || (variant === 'health' && status === 'Healthy');
  return (
    <span className={`text-xs px-2 py-0.5 rounded font-medium ${
      isGood ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
    }`}>
      {isGood ? '✅' : '❌'} {status}
    </span>
  );
};

const ChartCard: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => (
  <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
    <div className="px-4 py-3 border-b border-gray-200 font-semibold text-sm text-gray-700">{title}</div>
    <div className="p-4">{children}</div>
  </div>
);

// ─── Main Component ─────────────────────────────────────────────────

const DevSecOpsPipeline: React.FC = () => {
  const totalPipelines = 156;
  const successRate = 94.2;
  const avgBuildTime = '9m 45s';
  const criticalIssues = 0;

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">DevSecOps 流水线</h1>
        <p className="text-gray-500 text-sm mt-1">GitHub Actions CI/CD · ArgoCD 同步 · Trivy 安全扫描 · Ragas 质量评估</p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <div className="flex items-center gap-2">
            <span className="text-blue-500 text-lg">🔀</span>
            <span className="text-xs text-gray-500">总运行次数</span>
          </div>
          <div className="text-2xl font-bold text-gray-800 mt-1">{totalPipelines}</div>
          <div className="text-xs text-gray-400 mt-1">最近 30 天</div>
        </div>
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <div className="flex items-center gap-2">
            <span className="text-green-500 text-lg">✅</span>
            <span className="text-xs text-gray-500">成功率</span>
          </div>
          <div className="text-2xl font-bold text-gray-800 mt-1">{successRate}%</div>
          <div className="text-xs text-gray-400 mt-1">目标: &ge;90%</div>
        </div>
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <div className="flex items-center gap-2">
            <span className="text-amber-500 text-lg">⚡</span>
            <span className="text-xs text-gray-500">平均构建时间</span>
          </div>
          <div className="text-2xl font-bold text-gray-800 mt-1">{avgBuildTime}</div>
          <div className="text-xs text-gray-400 mt-1">包含 AI 评估</div>
        </div>
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <div className="flex items-center gap-2">
            <span className="text-green-500 text-lg">🛡️</span>
            <span className="text-xs text-gray-500">安全问题</span>
          </div>
          <div className="text-2xl font-bold text-green-600 mt-1">{criticalIssues} CRITICAL</div>
          <div className="text-xs text-gray-400 mt-1">Trivy 扫描</div>
        </div>
      </div>

      {/* CI Pipeline Visualization */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-6">
        <div className="px-4 py-3 border-b border-gray-200 font-semibold text-sm text-gray-700">
          CI 流水线 (GitHub Actions)
        </div>
        <div className="p-4">
          {/* Pipeline Steps - Visual Flow */}
          <div className="flex items-center gap-0 overflow-x-auto pb-2">
            {ciJobs.map((job, idx) => (
              <React.Fragment key={job.name}>
                {idx > 0 && <span className="text-gray-300 text-sm mx-1">→</span>}
                <div className="flex flex-col items-center shrink-0 min-w-[100px]">
                  <StatusIcon status={job.status} />
                  <span className="text-xs font-medium text-gray-700 mt-1">{job.name}</span>
                  <span className="text-xs text-gray-400">{job.duration}</span>
                  <span className="text-xs text-gray-400">{job.lastRun}</span>
                  {job.metrics && (
                    <span className="text-xs text-blue-600 mt-0.5 font-medium">{job.metrics}</span>
                  )}
                </div>
              </React.Fragment>
            ))}
          </div>

          {/* CI Job Detail Table */}
          <div className="mt-4 bg-gray-50 rounded-lg overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-600 text-left">
                  <th className="px-4 py-2 font-medium text-xs">步骤</th>
                  <th className="px-4 py-2 font-medium text-xs">状态</th>
                  <th className="px-4 py-2 font-medium text-xs">耗时</th>
                  <th className="px-4 py-2 font-medium text-xs">最近运行</th>
                  <th className="px-4 py-2 font-medium text-xs">指标</th>
                </tr>
              </thead>
              <tbody>
                {ciJobs.map(job => (
                  <tr key={job.name} className="border-t border-gray-200">
                    <td className="px-4 py-2 font-medium text-xs">{job.name}</td>
                    <td className="px-4 py-2">
                      <span className={`text-xs px-2 py-0.5 rounded font-medium ${
                        job.status === 'success' ? 'bg-green-100 text-green-700'
                          : job.status === 'failure' ? 'bg-red-100 text-red-700'
                          : 'bg-amber-100 text-amber-700'
                      }`}>
                        {job.status === 'success' ? '成功' : job.status === 'failure' ? '失败' : '运行中'}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-xs text-gray-600">{job.duration}</td>
                    <td className="px-4 py-2 text-xs text-gray-400">{job.lastRun}</td>
                    <td className="px-4 py-2 text-xs text-gray-500">{job.metrics || '--'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* CD Deployment Status */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-6">
        <div className="px-4 py-3 border-b border-gray-200 font-semibold text-sm text-gray-700">
          CD 部署状态 (ArgoCD)
        </div>
        <div className="p-4">
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
            <div>
              <span className="text-xs text-gray-500">应用名称</span>
              <div className="text-sm font-semibold text-gray-800 mt-1 font-mono">{cdStatus.appName}</div>
            </div>
            <div>
              <span className="text-xs text-gray-500">同步状态</span>
              <div className="mt-1">
                <StatusBadge status={cdStatus.syncStatus} variant="sync" />
              </div>
            </div>
            <div>
              <span className="text-xs text-gray-500">健康状态</span>
              <div className="mt-1">
                <StatusBadge status={cdStatus.healthStatus} variant="health" />
              </div>
            </div>
            <div>
              <span className="text-xs text-gray-500">最后同步</span>
              <div className="text-sm text-gray-800 mt-1">{cdStatus.lastSync}</div>
            </div>
            <div>
              <span className="text-xs text-gray-500">Revision</span>
              <div className="text-sm font-mono text-gray-800 mt-1">{cdStatus.revision}</div>
            </div>
            <div>
              <span className="text-xs text-gray-500">命名空间</span>
              <div className="text-sm font-mono text-gray-800 mt-1">{cdStatus.namespace}</div>
            </div>
          </div>
          <div className="mt-4 flex items-center gap-2 text-xs text-gray-400">
            <span>📦</span>
            <span>GitOps 模式 · Git commit 自动触发同步 · 回滚支持</span>
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        {/* Security Scan Results */}
        <ChartCard title="Trivy 漏洞扫描结果">
          {/* Current Summary */}
          <div className="grid grid-cols-4 gap-2 mb-4">
            <div className="text-center p-2 rounded bg-red-50">
              <div className="text-lg font-bold text-red-600">{vulnData.critical}</div>
              <div className="text-xs text-red-500">CRITICAL</div>
            </div>
            <div className="text-center p-2 rounded bg-orange-50">
              <div className="text-lg font-bold text-orange-600">{vulnData.high}</div>
              <div className="text-xs text-orange-500">HIGH</div>
            </div>
            <div className="text-center p-2 rounded bg-amber-50">
              <div className="text-lg font-bold text-amber-600">{vulnData.medium}</div>
              <div className="text-xs text-amber-500">MEDIUM</div>
            </div>
            <div className="text-center p-2 rounded bg-blue-50">
              <div className="text-lg font-bold text-blue-600">{vulnData.low}</div>
              <div className="text-xs text-blue-500">LOW</div>
            </div>
          </div>

          {/* Trend Chart */}
          <div className="mt-2">
            <div className="text-xs text-gray-500 mb-2">近 7 天趋势</div>
            <ResponsiveContainer width="100%" height={180}>
              <BarChart data={vulnTrend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="day" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="critical" stackId="a" fill="#ef4444" name="CRITICAL" radius={[0, 0, 0, 0]} />
                <Bar dataKey="high" stackId="a" fill="#f97316" name="HIGH" radius={[0, 0, 0, 0]} />
                <Bar dataKey="medium" stackId="a" fill="#f59e0b" name="MEDIUM" radius={[0, 0, 0, 0]} />
                <Bar dataKey="low" stackId="a" fill="#3b82f6" name="LOW" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        {/* Ragas Evaluation Trend */}
        <ChartCard title="Ragas 评估趋势">
          <div className="text-xs text-gray-500 mb-2">近 7 次运行评分 · 阈值 0.7</div>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={ragasTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="run" tick={{ fontSize: 10 }} />
              <YAxis domain={[0.5, 1.0]} tick={{ fontSize: 10 }} tickFormatter={v => v.toFixed(2)} />
              <Tooltip formatter={(value: unknown) => typeof value === 'number' ? value.toFixed(3) : String(value)} />
              <ReferenceLine y={0.7} stroke="#22c55e" strokeDasharray="6 3" label={{ value: '阈值 0.7', position: 'right', fontSize: 10, fill: '#22c55e' }} />
              <Line type="monotone" dataKey="faithfulness" stroke="#3b82f6" strokeWidth={2} dot={{ r: 3 }} name="Faithfulness" />
              <Line type="monotone" dataKey="answerRelevancy" stroke="#f59e0b" strokeWidth={2} dot={{ r: 3 }} name="Answer Relevancy" />
              <Line type="monotone" dataKey="contextRecall" stroke="#8b5cf6" strokeWidth={2} dot={{ r: 3 }} name="Context Recall" />
            </LineChart>
          </ResponsiveContainer>

          {/* Latest Scores */}
          <div className="grid grid-cols-3 gap-2 mt-3">
            <div className="text-center p-2 rounded bg-blue-50">
              <div className="text-lg font-bold text-blue-600">{ragasTrend[ragasTrend.length - 1].faithfulness.toFixed(2)}</div>
              <div className="text-xs text-blue-500">Faithfulness</div>
            </div>
            <div className="text-center p-2 rounded bg-amber-50">
              <div className="text-lg font-bold text-amber-600">{ragasTrend[ragasTrend.length - 1].answerRelevancy.toFixed(2)}</div>
              <div className="text-xs text-amber-500">Answer Relevancy</div>
            </div>
            <div className="text-center p-2 rounded bg-purple-50">
              <div className="text-lg font-bold text-purple-600">{ragasTrend[ragasTrend.length - 1].contextRecall.toFixed(2)}</div>
              <div className="text-xs text-purple-500">Context Recall</div>
            </div>
          </div>
        </ChartCard>
      </div>

      {/* Security Trend Analysis */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
        <div className="px-4 py-3 border-b border-gray-200 font-semibold text-sm text-gray-700">
          安全评分趋势
        </div>
        <div className="p-4">
          <div className="flex items-center gap-4 mb-3">
            <div className="flex items-center gap-2">
              <span className="text-green-500">📉</span>
              <span className="text-xs text-gray-500">漏洞总数从 Day 1 的 17 个降至 Day 7 的 7 个</span>
            </div>
          </div>
          <ResponsiveContainer width="100%" height={160}>
            <LineChart data={vulnTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="day" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Line type="monotone" dataKey="critical" stroke="#ef4444" strokeWidth={2} dot={{ r: 3 }} name="CRITICAL" />
              <Line type="monotone" dataKey="high" stroke="#f97316" strokeWidth={2} dot={{ r: 3 }} name="HIGH" />
              <Line type="monotone" dataKey="medium" stroke="#f59e0b" strokeWidth={2} dot={{ r: 3 }} name="MEDIUM" />
              <Line type="monotone" dataKey="low" stroke="#3b82f6" strokeWidth={2} dot={{ r: 3 }} name="LOW" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </ArchLayout>
  );
};

export default DevSecOpsPipeline;
