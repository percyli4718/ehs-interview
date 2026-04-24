import React, { useState } from 'react';
import {
  LineChart, Line, RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Legend,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import ArchLayout from '../components/ArchLayout';

// ── Mock data ──────────────────────────────────────────────────────────────

const summaryCards = [
  { title: '实验总数', value: '8', icon: '🧪', trend: '3 活跃' },
  { title: '模型版本', value: '12', icon: '📦', trend: '4 已部署' },
  { title: '最高准确率', value: '96.8%', icon: '🎯', trend: 'risk_perception v3' },
  { title: '训练时长', value: '2h 45m', icon: '⏱️', trend: '平均 20.6min/实验' },
];

interface Experiment {
  id: string;
  name: string;
  status: 'completed' | 'running' | 'failed';
  runs: number;
  bestMetric: string;
  lastUpdated: string;
}

const experiments: Experiment[] = [
  { id: '1', name: 'risk_perception_baseline', status: 'completed', runs: 5, bestMetric: '0.92', lastUpdated: '2小时前' },
  { id: '2', name: 'risk_perception_qlora', status: 'completed', runs: 3, bestMetric: '0.968', lastUpdated: '1天前' },
  { id: '3', name: 'path_planning_optimization', status: 'running', runs: 2, bestMetric: '0.88', lastUpdated: '30分钟前' },
  { id: '4', name: 'resource_dispatch_ablation', status: 'completed', runs: 8, bestMetric: '0.94', lastUpdated: '2天前' },
  { id: '5', name: 'evacuation_route_planning', status: 'completed', runs: 4, bestMetric: '0.91', lastUpdated: '3天前' },
  { id: '6', name: 'multimodal_hazard_detection', status: 'completed', runs: 6, bestMetric: '0.935', lastUpdated: '4天前' },
  { id: '7', name: 'prompt_auto_research_v1', status: 'failed', runs: 1, bestMetric: '0.72', lastUpdated: '5天前' },
  { id: '8', name: 'prompt_auto_research_v2', status: 'completed', runs: 10, bestMetric: '0.951', lastUpdated: '1天前' },
];

interface Model {
  name: string;
  version: string;
  stage: 'Production' | 'Staging' | 'Archived';
  framework: string;
  accuracy: string;
  deployedAt: string;
}

const models: Model[] = [
  { name: 'risk_perception', version: 'v3', stage: 'Production', framework: 'QLoRA-7B', accuracy: '96.8%', deployedAt: '1天前' },
  { name: 'path_planning', version: 'v2', stage: 'Staging', framework: 'QLoRA-7B', accuracy: '88.0%', deployedAt: '2天前' },
  { name: 'resource_dispatch', version: 'v1', stage: 'Production', framework: 'QLoRA-7B', accuracy: '94.0%', deployedAt: '3天前' },
  { name: 'multimodal_hazard', version: 'v2', stage: 'Archived', framework: 'QLoRA-13B', accuracy: '93.5%', deployedAt: '5天前' },
  { name: 'evacuation_route', version: 'v1', stage: 'Production', framework: 'QLoRA-7B', accuracy: '91.0%', deployedAt: '4天前' },
];

const trainingCurves = Array.from({ length: 20 }, (_, i) => ({
  epoch: i + 1,
  loss_v3: +(0.5 * Math.exp(-0.15 * i) + 0.02).toFixed(4),
  loss_v2: +(0.5 * Math.exp(-0.12 * i) + 0.05).toFixed(4),
  accuracy_v3: +(1 - 0.5 * Math.exp(-0.15 * i)).toFixed(4),
  accuracy_v2: +(1 - 0.5 * Math.exp(-0.12 * i)).toFixed(4),
}));

const radarData = [
  { dimension: '准确率', risk_perception: 96.8, path_planning: 88.0, resource_dispatch: 94.0 },
  { dimension: '延迟 (ms)', risk_perception: 85.0, path_planning: 92.0, resource_dispatch: 88.0 },
  { dimension: '内存效率', risk_perception: 90.0, path_planning: 78.0, resource_dispatch: 86.0 },
  { dimension: '训练成本', risk_perception: 82.0, path_planning: 88.0, resource_dispatch: 90.0 },
  { dimension: '鲁棒性', risk_perception: 94.0, path_planning: 76.0, resource_dispatch: 91.0 },
];

interface RunDetail {
  runId: string;
  status: 'FINISHED' | 'FAILED' | 'RUNNING';
  params: { learning_rate: string; epochs: string; batch_size: string };
  metrics: { accuracy: string; loss: string };
  duration: string;
}

const runDetails: Record<string, RunDetail[]> = {
  '2': [
    { runId: 'qlora-a1b2c3', status: 'FINISHED', params: { learning_rate: '2e-4', epochs: '3', batch_size: '16' }, metrics: { accuracy: '0.968', loss: '0.082' }, duration: '45min' },
    { runId: 'qlora-d4e5f6', status: 'FINISHED', params: { learning_rate: '1e-4', epochs: '5', batch_size: '8' }, metrics: { accuracy: '0.955', loss: '0.105' }, duration: '1h 12min' },
    { runId: 'qlora-g7h8i9', status: 'FAILED', params: { learning_rate: '5e-4', epochs: '3', batch_size: '32' }, metrics: { accuracy: '-', loss: '-' }, duration: '8min' },
  ],
  '3': [
    { runId: 'path-j1k2l3', status: 'RUNNING', params: { learning_rate: '3e-4', epochs: '5', batch_size: '16' }, metrics: { accuracy: '0.88', loss: '0.22' }, duration: '30min (进行中)' },
    { runId: 'path-m4n5o6', status: 'FINISHED', params: { learning_rate: '1e-4', epochs: '3', batch_size: '8' }, metrics: { accuracy: '0.82', loss: '0.31' }, duration: '25min' },
  ],
};

// ── Helpers ────────────────────────────────────────────────────────────────

const expStatusColor: Record<Experiment['status'], string> = {
  completed: 'bg-green-100 text-green-700 border-green-300',
  running: 'bg-yellow-100 text-yellow-700 border-yellow-300',
  failed: 'bg-red-100 text-red-700 border-red-300',
};

const expStatusLabel: Record<Experiment['status'], string> = {
  completed: '完成',
  running: '运行中',
  failed: '失败',
};

const stageColor: Record<Model['stage'], string> = {
  Production: 'bg-blue-100 text-blue-700 border-blue-300',
  Staging: 'bg-yellow-100 text-yellow-700 border-yellow-300',
  Archived: 'bg-gray-100 text-gray-600 border-gray-300',
};

const stageLabel: Record<Model['stage'], string> = {
  Production: '生产',
  Staging: '预发',
  Archived: '归档',
};

const runStatusColor: Record<RunDetail['status'], string> = {
  FINISHED: 'bg-green-100 text-green-700 border-green-300',
  FAILED: 'bg-red-100 text-red-700 border-red-300',
  RUNNING: 'bg-blue-100 text-blue-700 border-blue-300',
};

const runStatusLabel: Record<RunDetail['status'], string> = {
  FINISHED: '完成',
  FAILED: '失败',
  RUNNING: '运行中',
};

// ── Page ───────────────────────────────────────────────────────────────────

const MLOpsRegistry: React.FC = () => {
  const [expandedExp, setExpandedExp] = useState<string | null>(null);

  const toggleExp = (id: string) => {
    setExpandedExp(prev => prev === id ? null : id);
  };

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">MLOps 模型注册表</h1>
        <p className="text-gray-500 text-sm mt-1">模型管理 · 实验追踪 · 训练指标 · 版本对比</p>
      </div>

      {/* Section 1: Summary Cards */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        {summaryCards.map(card => (
          <div key={card.title} className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm hover:shadow-md transition-shadow">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs text-gray-500">{card.title}</span>
              <span className="text-lg">{card.icon}</span>
            </div>
            <div className="text-2xl font-bold text-gray-800">{card.value}</div>
            <div className="text-xs text-gray-400 mt-1">{card.trend}</div>
          </div>
        ))}
      </div>

      {/* Section 2: Experiment List */}
      <div className="bg-white rounded-xl shadow border border-gray-200 mb-6">
        <div className="px-5 py-3 border-b border-gray-200">
          <h3 className="text-sm font-semibold text-gray-700">实验列表</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 text-gray-600 text-left">
                <th className="px-4 py-2.5 font-medium">ID</th>
                <th className="px-4 py-2.5 font-medium">名称</th>
                <th className="px-4 py-2.5 font-medium">状态</th>
                <th className="px-4 py-2.5 font-medium">Runs</th>
                <th className="px-4 py-2.5 font-medium">最佳指标</th>
                <th className="px-4 py-2.5 font-medium">更新时间</th>
                <th className="px-4 py-2.5 font-medium w-10"></th>
              </tr>
            </thead>
            <tbody>
              {experiments.map(exp => (
                <React.Fragment key={exp.id}>
                  <tr
                    className={`border-t cursor-pointer transition-colors ${expandedExp === exp.id ? 'bg-blue-50' : 'hover:bg-gray-50'}`}
                    onClick={() => toggleExp(exp.id)}
                  >
                    <td className="px-4 py-2.5 font-mono text-xs text-gray-500">#{exp.id}</td>
                    <td className="px-4 py-2.5 font-medium text-gray-800">{exp.name}</td>
                    <td className="px-4 py-2.5">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${expStatusColor[exp.status]}`}>
                        {expStatusLabel[exp.status]}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-gray-600">{exp.runs}</td>
                    <td className="px-4 py-2.5 font-mono text-xs text-green-600">{exp.bestMetric}</td>
                    <td className="px-4 py-2.5 text-xs text-gray-500">{exp.lastUpdated}</td>
                    <td className="px-4 py-2.5">
                      <svg
                        className={`w-4 h-4 text-gray-400 transition-transform ${expandedExp === exp.id ? 'rotate-180' : ''}`}
                        fill="none" stroke="currentColor" viewBox="0 0 24 24"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </td>
                  </tr>
                  {expandedExp === exp.id && runDetails[exp.id] && (
                    <tr>
                      <td colSpan={7} className="px-0">
                        <div className="bg-gray-50 px-5 py-3">
                          <h4 className="text-xs font-medium text-gray-500 mb-2">Run 详情</h4>
                          <table className="w-full text-xs">
                            <thead>
                              <tr className="text-gray-500 text-left">
                                <th className="py-1.5 font-medium">Run ID</th>
                                <th className="py-1.5 font-medium">状态</th>
                                <th className="py-1.5 font-medium">learning_rate</th>
                                <th className="py-1.5 font-medium">epochs</th>
                                <th className="py-1.5 font-medium">batch_size</th>
                                <th className="py-1.5 font-medium">accuracy</th>
                                <th className="py-1.5 font-medium">loss</th>
                                <th className="py-1.5 font-medium">时长</th>
                              </tr>
                            </thead>
                            <tbody>
                              {runDetails[exp.id]!.map(run => (
                                <tr key={run.runId} className="border-t border-gray-200">
                                  <td className="py-1.5 font-mono text-gray-700">{run.runId}</td>
                                  <td className="py-1.5">
                                    <span className={`inline-flex items-center px-1.5 py-0.5 rounded border ${runStatusColor[run.status]}`}>
                                      {runStatusLabel[run.status]}
                                    </span>
                                  </td>
                                  <td className="py-1.5 font-mono text-gray-600">{run.params.learning_rate}</td>
                                  <td className="py-1.5 font-mono text-gray-600">{run.params.epochs}</td>
                                  <td className="py-1.5 font-mono text-gray-600">{run.params.batch_size}</td>
                                  <td className="py-1.5 font-mono text-green-600">{run.metrics.accuracy}</td>
                                  <td className="py-1.5 font-mono text-gray-600">{run.metrics.loss}</td>
                                  <td className="py-1.5 text-gray-500">{run.duration}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Section 3: Model Registry */}
      <div className="bg-white rounded-xl shadow border border-gray-200 mb-6">
        <div className="px-5 py-3 border-b border-gray-200">
          <h3 className="text-sm font-semibold text-gray-700">模型注册表</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 text-gray-600 text-left">
                <th className="px-4 py-2.5 font-medium">模型名称</th>
                <th className="px-4 py-2.5 font-medium">版本</th>
                <th className="px-4 py-2.5 font-medium">阶段</th>
                <th className="px-4 py-2.5 font-medium">框架</th>
                <th className="px-4 py-2.5 font-medium">准确率</th>
                <th className="px-4 py-2.5 font-medium">部署时间</th>
              </tr>
            </thead>
            <tbody>
              {models.map(m => (
                <tr key={`${m.name}-${m.version}`} className="border-t hover:bg-gray-50 transition-colors">
                  <td className="px-4 py-2.5 font-medium text-gray-800">{m.name}</td>
                  <td className="px-4 py-2.5 font-mono text-xs text-gray-600">{m.version}</td>
                  <td className="px-4 py-2.5">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${stageColor[m.stage]}`}>
                      {stageLabel[m.stage]}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-xs text-gray-600">{m.framework}</td>
                  <td className="px-4 py-2.5 font-mono text-xs text-green-600">{m.accuracy}</td>
                  <td className="px-4 py-2.5 text-xs text-gray-500">{m.deployedAt}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Section 4: Training Metrics Chart */}
      <div className="grid grid-cols-2 gap-6 mb-6">
        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-3">Loss 收敛曲线</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={trainingCurves}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="epoch" tick={{ fontSize: 10 }} label={{ value: 'Epoch', position: 'insideBottom', offset: -5, fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} domain={[0, 0.6]} />
              <Tooltip formatter={(v: unknown) => typeof v === 'number' ? v.toFixed(4) : String(v)} />
              <Legend />
              <Line type="monotone" dataKey="loss_v3" name="v3 Loss" stroke="#3b82f6" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="loss_v2" name="v2 Loss" stroke="#94a3b8" strokeWidth={2} dot={false} strokeDasharray="5 5" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-3">Accuracy 收敛曲线</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={trainingCurves}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="epoch" tick={{ fontSize: 10 }} label={{ value: 'Epoch', position: 'insideBottom', offset: -5, fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} domain={[0.5, 1]} />
              <Tooltip formatter={(v: unknown) => typeof v === 'number' ? (v * 100).toFixed(2) + '%' : String(v)} />
              <Legend />
              <Line type="monotone" dataKey="accuracy_v3" name="v3 Accuracy" stroke="#10b981" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="accuracy_v2" name="v2 Accuracy" stroke="#94a3b8" strokeWidth={2} dot={false} strokeDasharray="5 5" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Section 5: Model Comparison Radar */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
        <h3 className="text-sm font-medium text-gray-700 mb-3">模型多维对比</h3>
        <div className="flex justify-center">
          <ResponsiveContainer width={500} height={350}>
            <RadarChart data={radarData}>
              <PolarGrid />
              <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 11 }} />
              <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 9 }} />
              <Radar name="risk_perception" dataKey="risk_perception" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.2} strokeWidth={2} />
              <Radar name="path_planning" dataKey="path_planning" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.2} strokeWidth={2} />
              <Radar name="resource_dispatch" dataKey="resource_dispatch" stroke="#10b981" fill="#10b981" fillOpacity={0.2} strokeWidth={2} />
              <Legend />
              <Tooltip formatter={(v: unknown) => typeof v === 'number' ? v.toFixed(1) : String(v)} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </ArchLayout>
  );
};

export default MLOpsRegistry;
