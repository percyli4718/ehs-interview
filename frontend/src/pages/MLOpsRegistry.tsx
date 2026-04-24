import React, { useState, useEffect, useCallback } from 'react';
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Legend, Tooltip, ResponsiveContainer,
} from 'recharts';
import axios from 'axios';
import ArchLayout from '../components/ArchLayout';

// ── Types ──────────────────────────────────────────────────────────────────

interface Run {
  run_id: string;
  status: 'running' | 'completed' | 'failed';
  metrics: Record<string, number>;
  params: Record<string, number>;
}

interface Experiment {
  id: string;
  name: string;
  runs: Run[];
}

interface ModelEntry {
  name: string;
  version: number;
  stage: 'Staging' | 'Production' | 'Archived';
  accuracy: number;
  deployed_at: string;
}

interface EvalEntry {
  eval_id: string;
  run_id: string;
  metrics: { name: string; score: number; passed: boolean }[];
  status: 'running' | 'completed' | 'failed';
  created_at: string;
}

// ── Helpers ────────────────────────────────────────────────────────────────

const statusBadge = (status: string, variant: 'train' | 'stage' = 'train') => {
  const map: Record<string, string> = variant === 'train'
    ? {
        completed: 'bg-green-100 text-green-700 border border-green-300',
        running: 'bg-yellow-100 text-yellow-700 border border-yellow-300',
        failed: 'bg-red-100 text-red-700 border border-red-300',
      }
    : {
        Production: 'bg-green-100 text-green-700 border border-green-300',
        Staging: 'bg-yellow-100 text-yellow-700 border border-yellow-300',
        Archived: 'bg-gray-100 text-gray-600 border border-gray-300',
      };
  const labelMap: Record<string, string> = variant === 'train'
    ? { completed: '完成', running: '运行中', failed: '失败' }
    : { Production: '生产', Staging: '预发', Archived: '归档' };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${map[status] || 'bg-gray-100 text-gray-600'}`}>
      {labelMap[status] || status}
    </span>
  );
};

const formatDuration = (seconds: number): string => {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}m ${s}s`;
};

const MOCK_EVAL_HISTORY: EvalEntry[] = [
  {
    eval_id: 'eval-001', run_id: 'run-abc-123', status: 'completed', created_at: '2026-04-22T10:00:00Z',
    metrics: [
      { name: 'faithfulness', score: 0.87, passed: true },
      { name: 'answer_relevancy', score: 0.72, passed: true },
      { name: 'context_recall', score: 0.65, passed: false },
      { name: 'context_precision', score: 0.91, passed: true },
    ],
  },
  {
    eval_id: 'eval-002', run_id: 'run-def-456', status: 'completed', created_at: '2026-04-21T14:30:00Z',
    metrics: [
      { name: 'faithfulness', score: 0.58, passed: false },
      { name: 'answer_relevancy', score: 0.81, passed: true },
      { name: 'context_recall', score: 0.74, passed: true },
      { name: 'context_precision', score: 0.69, passed: false },
    ],
  },
  {
    eval_id: 'eval-003', run_id: 'run-ghi-789', status: 'completed', created_at: '2026-04-20T09:15:00Z',
    metrics: [
      { name: 'faithfulness', score: 0.93, passed: true },
      { name: 'answer_relevancy', score: 0.88, passed: true },
      { name: 'context_recall', score: 0.90, passed: true },
      { name: 'context_precision', score: 0.85, passed: true },
    ],
  },
];

// ── Tab 1: Training Jobs ───────────────────────────────────────────────────

const TrainingJobsTab: React.FC = () => {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(true);
  const [showStartDialog, setShowStartDialog] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [runningSeconds, setRunningSeconds] = useState<Record<string, number>>({});

  // Form state
  const [formExperiment, setFormExperiment] = useState('');
  const [formModel, setFormModel] = useState('');
  const [formLearningRate, setFormLearningRate] = useState('0.0001');
  const [formEpochs, setFormEpochs] = useState('3');
  const [formBatchSize, setFormBatchSize] = useState('4');

  const fetchExperiments = useCallback(async () => {
    try {
      const res = await axios.get<{ experiments: Experiment[] }>('/api/mlops/experiments');
      setExperiments(res.data.experiments);
      // Track running jobs
      const newTimers: Record<string, number> = { ...runningSeconds };
      res.data.experiments.forEach(exp => {
        exp.runs.forEach(run => {
          if (run.status === 'running' && !newTimers[run.run_id]) {
            newTimers[run.run_id] = 0;
          }
        });
      });
      setRunningSeconds(newTimers);
    } catch (err) {
      console.error('Failed to fetch experiments', err);
      alert('获取实验数据失败');
    } finally {
      setLoading(false);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    fetchExperiments();
    const interval = setInterval(fetchExperiments, 10000);
    return () => clearInterval(interval);
  }, [fetchExperiments]);

  // Tick running seconds
  useEffect(() => {
    const tick = setInterval(() => {
      setRunningSeconds(prev => {
        const next = { ...prev };
        Object.keys(next).forEach(k => { next[k] = (next[k] || 0) + 1; });
        return next;
      });
    }, 1000);
    return () => clearInterval(tick);
  }, []);

  const handleStartTraining = async () => {
    if (!formExperiment || !formModel) {
      alert('请选择实验和模型');
      return;
    }
    setSubmitting(true);
    try {
      await axios.post('/api/mlops/train/start', {
        experiment: formExperiment,
        model: formModel,
        params: {
          learning_rate: parseFloat(formLearningRate),
          epochs: parseInt(formEpochs, 10),
          batch_size: parseInt(formBatchSize, 10),
        },
      });
      setShowStartDialog(false);
      setFormExperiment('');
      setFormModel('');
      fetchExperiments();
    } catch (err) {
      console.error('Failed to start training', err);
      alert('启动训练失败');
    } finally {
      setSubmitting(false);
    }
  };

  const handleStop = async (runId: string) => {
    if (!confirm(`确定要停止运行 ${runId} 吗？`)) return;
    try {
      await axios.post(`/api/mlops/train/${runId}/stop`);
      fetchExperiments();
    } catch (err) {
      console.error('Failed to stop training', err);
      alert('停止训练失败');
    }
  };

  const allRuns = experiments.flatMap(exp =>
    exp.runs.map(run => ({ ...run, experimentName: exp.name }))
  );

  return (
    <div>
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-800">训练作业</h2>
        <button
          onClick={() => setShowStartDialog(true)}
          className="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors"
        >
          启动训练
        </button>
      </div>

      {loading ? (
        <div className="flex justify-center py-12 text-gray-400">加载中...</div>
      ) : allRuns.length === 0 ? (
        <div className="flex justify-center py-12 text-gray-400">暂无训练作业</div>
      ) : (
        <div className="bg-white rounded-xl shadow border border-gray-200 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 text-gray-600 text-left">
                <th className="px-4 py-2.5 font-medium">Run ID</th>
                <th className="px-4 py-2.5 font-medium">实验</th>
                <th className="px-4 py-2.5 font-medium">状态</th>
                <th className="px-4 py-2.5 font-medium">已运行时间</th>
                <th className="px-4 py-2.5 font-medium">Loss</th>
                <th className="px-4 py-2.5 font-medium">Accuracy</th>
                <th className="px-4 py-2.5 font-medium">操作</th>
              </tr>
            </thead>
            <tbody>
              {allRuns.map(run => (
                <tr key={run.run_id} className="border-t hover:bg-gray-50 transition-colors">
                  <td className="px-4 py-2.5 font-mono text-xs text-gray-700">{run.run_id}</td>
                  <td className="px-4 py-2.5 text-gray-800">{run.experimentName}</td>
                  <td className="px-4 py-2.5">{statusBadge(run.status)}</td>
                  <td className="px-4 py-2.5 text-gray-600 font-mono text-xs">
                    {run.status === 'running' ? formatDuration(runningSeconds[run.run_id] || 0) : '-'}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs text-gray-600">
                    {run.metrics?.loss != null ? run.metrics.loss.toFixed(4) : '-'}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs text-green-600">
                    {run.metrics?.accuracy != null ? (run.metrics.accuracy * 100).toFixed(1) + '%' : '-'}
                  </td>
                  <td className="px-4 py-2.5">
                    {run.status === 'running' && (
                      <button
                        onClick={() => handleStop(run.run_id)}
                        className="px-2 py-1 bg-red-50 text-red-600 text-xs rounded border border-red-200 hover:bg-red-100 transition-colors"
                      >
                        Stop
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Start Training Dialog */}
      {showStartDialog && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-md p-6">
            <h3 className="text-lg font-semibold text-gray-800 mb-4">启动训练</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">实验选择</label>
                <input
                  type="text"
                  value={formExperiment}
                  onChange={e => setFormExperiment(e.target.value)}
                  placeholder="输入实验名称"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">模型架构</label>
                <input
                  type="text"
                  value={formModel}
                  onChange={e => setFormModel(e.target.value)}
                  placeholder="输入模型名称"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Learning Rate</label>
                  <input
                    type="number"
                    step="any"
                    value={formLearningRate}
                    onChange={e => setFormLearningRate(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Epochs</label>
                  <input
                    type="number"
                    min="1"
                    value={formEpochs}
                    onChange={e => setFormEpochs(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Batch Size</label>
                  <input
                    type="number"
                    min="1"
                    value={formBatchSize}
                    onChange={e => setFormBatchSize(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setShowStartDialog(false)}
                className="px-4 py-2 text-sm text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                取消
              </button>
              <button
                onClick={handleStartTraining}
                disabled={submitting}
                className="px-4 py-2 text-sm text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
              >
                {submitting ? '提交中...' : '提交'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// ── Tab 2: Model Registry ──────────────────────────────────────────────────

const ModelRegistryTab: React.FC = () => {
  const [models, setModels] = useState<ModelEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [showPromoteDialog, setShowPromoteDialog] = useState(false);
  const [showDeployDialog, setShowDeployDialog] = useState(false);
  const [showRegisterDialog, setShowRegisterDialog] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [selectedModel, setSelectedModel] = useState<ModelEntry | null>(null);

  // Promote form
  const [promoteStage, setPromoteStage] = useState<'Staging' | 'Production' | 'Archived'>('Production');

  // Deploy form
  const [deployNamespace, setDeployNamespace] = useState('ehs-production');
  const [deployReplicas, setDeployReplicas] = useState('2');

  // Register form
  const [regName, setRegName] = useState('');
  const [regRunId, setRegRunId] = useState('');
  const [regVersion, setRegVersion] = useState('1');
  const [regDescription, setRegDescription] = useState('');

  const fetchModels = useCallback(async () => {
    try {
      const res = await axios.get<{ models: ModelEntry[] }>('/api/mlops/models');
      setModels(res.data.models);
    } catch (err) {
      console.error('Failed to fetch models', err);
      alert('获取模型列表失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchModels();
  }, [fetchModels]);

  const handlePromote = async () => {
    if (!selectedModel) return;
    setSubmitting(true);
    try {
      await axios.post(`/api/mlops/models/${selectedModel.name}/promote`, { stage: promoteStage });
      setShowPromoteDialog(false);
      fetchModels();
    } catch (err) {
      console.error('Failed to promote model', err);
      alert('模型升级失败');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeploy = async () => {
    if (!selectedModel) return;
    setSubmitting(true);
    try {
      await axios.post(`/api/mlops/models/${selectedModel.name}/deploy`, {
        namespace: deployNamespace,
        replicas: parseInt(deployReplicas, 10),
      });
      setShowDeployDialog(false);
      fetchModels();
    } catch (err) {
      console.error('Failed to deploy model', err);
      alert('模型部署失败');
    } finally {
      setSubmitting(false);
    }
  };

  const openPromote = (m: ModelEntry) => {
    setSelectedModel(m);
    setPromoteStage(m.stage === 'Staging' ? 'Production' : m.stage === 'Production' ? 'Archived' : 'Staging');
    setShowPromoteDialog(true);
  };

  const openDeploy = (m: ModelEntry) => {
    setSelectedModel(m);
    setShowDeployDialog(true);
  };

  const openRollback = (m: ModelEntry) => {
    setSelectedModel(m);
    setPromoteStage('Staging');
    setShowPromoteDialog(true);
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-800">模型注册表</h2>
        <button
          onClick={() => setShowRegisterDialog(true)}
          className="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors"
        >
          注册新模型
        </button>
      </div>

      {loading ? (
        <div className="flex justify-center py-12 text-gray-400">加载中...</div>
      ) : models.length === 0 ? (
        <div className="flex justify-center py-12 text-gray-400">暂无模型</div>
      ) : (
        <div className="bg-white rounded-xl shadow border border-gray-200 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 text-gray-600 text-left">
                <th className="px-4 py-2.5 font-medium">名称</th>
                <th className="px-4 py-2.5 font-medium">版本</th>
                <th className="px-4 py-2.5 font-medium">阶段</th>
                <th className="px-4 py-2.5 font-medium">准确率</th>
                <th className="px-4 py-2.5 font-medium">部署时间</th>
                <th className="px-4 py-2.5 font-medium">操作</th>
              </tr>
            </thead>
            <tbody>
              {models.map(m => (
                <tr key={m.name} className="border-t hover:bg-gray-50 transition-colors">
                  <td className="px-4 py-2.5 font-medium text-gray-800">{m.name}</td>
                  <td className="px-4 py-2.5 font-mono text-xs text-gray-600">v{m.version}</td>
                  <td className="px-4 py-2.5">{statusBadge(m.stage, 'stage')}</td>
                  <td className="px-4 py-2.5 font-mono text-xs text-green-600">
                    {(m.accuracy * 100).toFixed(1)}%
                  </td>
                  <td className="px-4 py-2.5 text-xs text-gray-500">
                    {m.deployed_at ? new Date(m.deployed_at).toLocaleString('zh-CN') : '-'}
                  </td>
                  <td className="px-4 py-2.5 space-x-1">
                    <button
                      onClick={() => openPromote(m)}
                      className="px-2 py-1 text-xs bg-yellow-50 text-yellow-700 border border-yellow-200 rounded hover:bg-yellow-100 transition-colors"
                    >
                      Promote
                    </button>
                    <button
                      onClick={() => openDeploy(m)}
                      className="px-2 py-1 text-xs bg-blue-50 text-blue-700 border border-blue-200 rounded hover:bg-blue-100 transition-colors"
                    >
                      Deploy
                    </button>
                    <button
                      onClick={() => openRollback(m)}
                      className="px-2 py-1 text-xs bg-gray-50 text-gray-600 border border-gray-200 rounded hover:bg-gray-100 transition-colors"
                    >
                      Rollback
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Promote Dialog */}
      {showPromoteDialog && selectedModel && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-sm p-6">
            <h3 className="text-lg font-semibold text-gray-800 mb-4">Promote 模型</h3>
            <p className="text-sm text-gray-500 mb-3">将 <span className="font-medium text-gray-800">{selectedModel.name}</span> 升级到：</p>
            <select
              value={promoteStage}
              onChange={e => setPromoteStage(e.target.value as typeof promoteStage)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm mb-4 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="Staging">Staging (预发)</option>
              <option value="Production">Production (生产)</option>
              <option value="Archived">Archived (归档)</option>
            </select>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => setShowPromoteDialog(false)}
                className="px-4 py-2 text-sm text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                取消
              </button>
              <button
                onClick={handlePromote}
                disabled={submitting}
                className="px-4 py-2 text-sm text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
              >
                {submitting ? '处理中...' : '确认'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Deploy Dialog */}
      {showDeployDialog && selectedModel && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-sm p-6">
            <h3 className="text-lg font-semibold text-gray-800 mb-4">部署模型</h3>
            <p className="text-sm text-gray-500 mb-3">部署 <span className="font-medium text-gray-800">{selectedModel.name}</span></p>
            <div className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">命名空间</label>
                <select
                  value={deployNamespace}
                  onChange={e => setDeployNamespace(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="ehs-production">ehs-production</option>
                  <option value="ehs-staging">ehs-staging</option>
                  <option value="ehs-dev">ehs-dev</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">副本数</label>
                <input
                  type="number"
                  min="1"
                  value={deployReplicas}
                  onChange={e => setDeployReplicas(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setShowDeployDialog(false)}
                className="px-4 py-2 text-sm text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                取消
              </button>
              <button
                onClick={handleDeploy}
                disabled={submitting}
                className="px-4 py-2 text-sm text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
              >
                {submitting ? '部署中...' : '部署'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Register New Model Dialog */}
      {showRegisterDialog && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-md p-6">
            <h3 className="text-lg font-semibold text-gray-800 mb-4">注册新模型</h3>
            <div className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">模型名称</label>
                <input
                  type="text"
                  value={regName}
                  onChange={e => setRegName(e.target.value)}
                  placeholder="ehs-risk-detector"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Run ID</label>
                <input
                  type="text"
                  value={regRunId}
                  onChange={e => setRegRunId(e.target.value)}
                  placeholder="run-xxx-xxx"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">版本</label>
                <input
                  type="number"
                  min="1"
                  value={regVersion}
                  onChange={e => setRegVersion(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">描述</label>
                <textarea
                  value={regDescription}
                  onChange={e => setRegDescription(e.target.value)}
                  rows={2}
                  placeholder="模型描述..."
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setShowRegisterDialog(false)}
                className="px-4 py-2 text-sm text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                取消
              </button>
              <button
                onClick={() => { setShowRegisterDialog(false); fetchModels(); }}
                className="px-4 py-2 text-sm text-white bg-blue-600 rounded-lg hover:bg-blue-700"
              >
                注册
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// ── Tab 3: Experiment Comparison ───────────────────────────────────────────

const ExperimentCompareTab: React.FC = () => {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedExpIds, setSelectedExpIds] = useState<string[]>([]);
  const [compareResult, setCompareResult] = useState<Run[] | null>(null);
  const [compareLoading, setCompareLoading] = useState(false);

  const fetchExperiments = async () => {
    setLoading(true);
    try {
      const res = await axios.get<{ experiments: Experiment[] }>('/api/mlops/experiments');
      setExperiments(res.data.experiments);
    } catch (err) {
      console.error('Failed to fetch experiments', err);
      alert('获取实验列表失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchExperiments();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const toggleExp = (id: string) => {
    setSelectedExpIds(prev =>
      prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
    );
  };

  const handleCompare = async () => {
    if (selectedExpIds.length < 2) {
      alert('请至少选择 2 个实验进行对比');
      return;
    }
    setCompareLoading(true);
    try {
      // Collect all run_ids from selected experiments
      const allRunIds: string[] = [];
      selectedExpIds.forEach(expId => {
        const exp = experiments.find(e => e.id === expId);
        if (exp) exp.runs.forEach(r => allRunIds.push(r.run_id));
      });

      // Try each selected experiment's compare endpoint
      const results: Run[] = [];
      for (const expId of selectedExpIds) {
        try {
          const exp = experiments.find(e => e.id === expId);
          if (!exp) continue;
          const runIds = exp.runs.map(r => r.run_id);
          const res = await axios.post<{ runs: Run[] }>(
            `/api/mlops/experiments/${expId}/compare`,
            { run_ids: runIds }
          );
          results.push(...res.data.runs);
        } catch {
          // If API fails, use local data as fallback
          const exp = experiments.find(e => e.id === expId);
          if (exp) results.push(...exp.runs);
        }
      }

      // If no API results, use local data
      if (results.length === 0) {
        selectedExpIds.forEach(expId => {
          const exp = experiments.find(e => e.id === expId);
          if (exp) results.push(...exp.runs);
        });
      }

      setCompareResult(results);
    } catch (err) {
      console.error('Failed to compare experiments', err);
      alert('对比失败');
    } finally {
      setCompareLoading(false);
    }
  };

  // Build radar data from compare results
  const radarData = React.useMemo(() => {
    if (!compareResult || compareResult.length === 0) return [];
    const dimensions = ['accuracy', 'loss', 'precision', 'recall', 'f1'];
    return dimensions.map(dim => {
      const entry: Record<string, string | number> = { dimension: dim };
      compareResult.forEach((run, i) => {
        entry[`run_${i}`] = run.metrics?.[dim] != null
          ? +(run.metrics[dim] * 100).toFixed(1)
          : 0;
      });
      return entry;
    });
  }, [compareResult]);

  // Collect all unique param keys and metric keys
  const allParamKeys = React.useMemo(() => {
    const keys = new Set<string>();
    compareResult?.forEach(run => Object.keys(run.params || {}).forEach(k => keys.add(k)));
    return Array.from(keys);
  }, [compareResult]);

  const allMetricKeys = React.useMemo(() => {
    const keys = new Set<string>();
    compareResult?.forEach(run => Object.keys(run.metrics || {}).forEach(k => keys.add(k)));
    return Array.from(keys);
  }, [compareResult]);

  return (
    <div>
      <h2 className="text-lg font-semibold text-gray-800 mb-4">实验对比</h2>

      {/* Experiment Selector */}
      <div className="bg-white rounded-xl shadow border border-gray-200 p-4 mb-6">
        <p className="text-sm text-gray-600 mb-3">选择要对比的实验（至少 2 个）：</p>
        {loading ? (
          <div className="text-gray-400 text-sm">加载中...</div>
        ) : (
          <div className="flex flex-wrap gap-3 mb-4">
            {experiments.map(exp => (
              <label
                key={exp.id}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg border cursor-pointer transition-colors ${
                  selectedExpIds.includes(exp.id)
                    ? 'border-blue-400 bg-blue-50 text-blue-700'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <input
                  type="checkbox"
                  checked={selectedExpIds.includes(exp.id)}
                  onChange={() => toggleExp(exp.id)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm">{exp.name}</span>
                <span className="text-xs text-gray-400">({exp.runs.length} runs)</span>
              </label>
            ))}
          </div>
        )}
        <button
          onClick={handleCompare}
          disabled={compareLoading || selectedExpIds.length < 2}
          className="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
        >
          {compareLoading ? '对比中...' : '对比'}
        </button>
      </div>

      {/* Comparison Results */}
      {compareResult && compareResult.length > 0 && (
        <>
          {/* Side-by-side table */}
          <div className="bg-white rounded-xl shadow border border-gray-200 overflow-x-auto mb-6">
            <div className="px-5 py-3 border-b border-gray-200">
              <h3 className="text-sm font-semibold text-gray-700">参数对比</h3>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 text-gray-600 text-left">
                  <th className="px-4 py-2.5 font-medium">参数 / 指标</th>
                  {compareResult.map((run, i) => (
                    <th key={i} className="px-4 py-2.5 font-mono text-xs text-gray-700">{run.run_id}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {allParamKeys.map(key => (
                  <tr key={`p-${key}`} className="border-t">
                    <td className="px-4 py-2 font-medium text-gray-700">{key}</td>
                    {compareResult.map((run, i) => (
                      <td key={i} className="px-4 py-2 font-mono text-xs text-gray-600">
                        {run.params?.[key] ?? '-'}
                      </td>
                    ))}
                  </tr>
                ))}
                {allMetricKeys.map(key => (
                  <tr key={`m-${key}`} className="border-t bg-gray-50">
                    <td className="px-4 py-2 font-medium text-green-700">{key}</td>
                    {compareResult.map((run, i) => (
                      <td key={i} className="px-4 py-2 font-mono text-xs text-green-600">
                        {run.metrics?.[key] != null ? run.metrics[key].toFixed(4) : '-'}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Radar Chart */}
          <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">指标雷达图</h3>
            <div className="flex justify-center">
              <ResponsiveContainer width={500} height={380}>
                <RadarChart data={radarData}>
                  <PolarGrid />
                  <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 11 }} />
                  <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 9 }} />
                  {compareResult.map((run, i) => {
                    const colors = ['#3b82f6', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6'];
                    return (
                      <Radar
                        key={i}
                        name={run.run_id}
                        dataKey={`run_${i}`}
                        stroke={colors[i % colors.length]}
                        fill={colors[i % colors.length]}
                        fillOpacity={0.15}
                        strokeWidth={2}
                      />
                    );
                  })}
                  <Legend />
                  <Tooltip formatter={(v: unknown) => typeof v === 'number' ? v.toFixed(1) + '%' : String(v)} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

// ── Tab 4: Evaluation Center ───────────────────────────────────────────────

const EvalCenterTab: React.FC = () => {
  const [evalHistory, setEvalHistory] = useState<EvalEntry[]>([]);
  const [runs, setRuns] = useState<{ run_id: string }[]>([]);
  const [loading, setLoading] = useState(true);
  const [showEvalDialog, setShowEvalDialog] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Eval form
  const [evalRunId, setEvalRunId] = useState('');
  const [evalMetrics, setEvalMetrics] = useState<string[]>([]);

  const METRIC_OPTIONS = [
    'faithfulness',
    'answer_relevancy',
    'context_recall',
    'context_precision',
  ];

  const METRIC_LABELS: Record<string, string> = {
    faithfulness: 'Faithfulness (忠实度)',
    answer_relevancy: 'Answer Relevancy (答案相关性)',
    context_recall: 'Context Recall (上下文召回)',
    context_precision: 'Context Precision (上下文精度)',
  };

  const fetchData = useCallback(async () => {
    try {
      // Try to fetch eval history from API
      const res = await axios.get<{ evals?: EvalEntry[]; experiments?: Experiment[] }>('/api/mlops/eval/history');
      if (res.data.evals && res.data.evals.length > 0) {
        setEvalHistory(res.data.evals);
      } else {
        // Use mock data as fallback
        setEvalHistory(MOCK_EVAL_HISTORY);
      }
      // Also try to get runs from experiments endpoint
      try {
        const expRes = await axios.get<{ experiments: Experiment[] }>('/api/mlops/experiments');
        const allRuns = expRes.data.experiments.flatMap(e => e.runs.map(r => ({ run_id: r.run_id })));
        setRuns(allRuns);
      } catch {
        setRuns([]);
      }
    } catch {
      setEvalHistory(MOCK_EVAL_HISTORY);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const toggleMetric = (metric: string) => {
    setEvalMetrics(prev =>
      prev.includes(metric) ? prev.filter(m => m !== metric) : [...prev, metric]
    );
  };

  const handleTriggerEval = async () => {
    if (!evalRunId || evalMetrics.length === 0) {
      alert('请选择 Run 和至少一个评估指标');
      return;
    }
    setSubmitting(true);
    try {
      await axios.post('/api/mlops/eval/trigger', {
        run_id: evalRunId,
        metrics: evalMetrics,
      });
      setShowEvalDialog(false);
      setEvalRunId('');
      setEvalMetrics([]);
      fetchData();
    } catch (err) {
      console.error('Failed to trigger evaluation', err);
      alert('触发评估失败');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-800">评估中心</h2>
        <button
          onClick={() => setShowEvalDialog(true)}
          className="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors"
        >
          运行评估
        </button>
      </div>

      {loading ? (
        <div className="flex justify-center py-12 text-gray-400">加载中...</div>
      ) : evalHistory.length === 0 ? (
        <div className="flex justify-center py-12 text-gray-400">暂无评估记录</div>
      ) : (
        <>
          {/* Latest eval results with score bars */}
          <div className="bg-white rounded-xl shadow border border-gray-200 p-5 mb-6">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">最新评估结果</h3>
            {evalHistory.filter(e => e.status === 'completed').slice(0, 3).map(entry => (
              <div key={entry.eval_id} className="mb-4 last:mb-0">
                <div className="flex items-center gap-3 mb-2">
                  <span className="font-mono text-xs text-gray-500">{entry.eval_id}</span>
                  <span className="text-xs text-gray-400">Run: {entry.run_id}</span>
                  <span className="text-xs text-gray-400">{new Date(entry.created_at).toLocaleString('zh-CN')}</span>
                </div>
                <div className="space-y-2">
                  {entry.metrics.map(m => (
                    <div key={m.name} className="flex items-center gap-3">
                      <span className="text-xs text-gray-600 w-40 shrink-0">{METRIC_LABELS[m.name] || m.name}</span>
                      <div className="flex-1 bg-gray-100 rounded-full h-3 overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all ${m.passed ? 'bg-green-500' : 'bg-red-500'}`}
                          style={{ width: `${m.score * 100}%` }}
                        />
                      </div>
                      <span className={`text-xs font-mono w-12 text-right ${m.passed ? 'text-green-600' : 'text-red-600'}`}>
                        {(m.score * 100).toFixed(0)}%
                      </span>
                      <span className={`text-xs px-1.5 py-0.5 rounded ${m.passed ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                        {m.passed ? '通过' : '未通过'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* Eval history table */}
          <div className="bg-white rounded-xl shadow border border-gray-200 overflow-x-auto">
            <div className="px-5 py-3 border-b border-gray-200">
              <h3 className="text-sm font-semibold text-gray-700">评估历史</h3>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 text-gray-600 text-left">
                  <th className="px-4 py-2.5 font-medium">评估 ID</th>
                  <th className="px-4 py-2.5 font-medium">Run ID</th>
                  <th className="px-4 py-2.5 font-medium">状态</th>
                  <th className="px-4 py-2.5 font-medium">指标</th>
                  <th className="px-4 py-2.5 font-medium">时间</th>
                </tr>
              </thead>
              <tbody>
                {evalHistory.map(entry => (
                  <tr key={entry.eval_id} className="border-t hover:bg-gray-50 transition-colors">
                    <td className="px-4 py-2.5 font-mono text-xs text-gray-700">{entry.eval_id}</td>
                    <td className="px-4 py-2.5 font-mono text-xs text-gray-600">{entry.run_id}</td>
                    <td className="px-4 py-2.5">{statusBadge(entry.status)}</td>
                    <td className="px-4 py-2.5">
                      <div className="flex flex-wrap gap-1">
                        {entry.metrics?.map(m => (
                          <span
                            key={m.name}
                            className={`inline-block px-1.5 py-0.5 text-xs rounded ${
                              m.passed ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'
                            }`}
                          >
                            {METRIC_LABELS[m.name] || m.name}: {(m.score * 100).toFixed(0)}%
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-xs text-gray-500">
                      {new Date(entry.created_at).toLocaleString('zh-CN')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {/* Run Eval Dialog */}
      {showEvalDialog && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-md p-6">
            <h3 className="text-lg font-semibold text-gray-800 mb-4">运行评估</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">选择 Run</label>
                {runs.length > 0 ? (
                  <select
                    value={evalRunId}
                    onChange={e => setEvalRunId(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="">-- 请选择 --</option>
                    {runs.map(r => (
                      <option key={r.run_id} value={r.run_id}>{r.run_id}</option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    value={evalRunId}
                    onChange={e => setEvalRunId(e.target.value)}
                    placeholder="输入 Run ID"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                )}
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">评估指标（多选）</label>
                <div className="space-y-2">
                  {METRIC_OPTIONS.map(metric => (
                    <label
                      key={metric}
                      className={`flex items-center gap-2 px-3 py-2 rounded-lg border cursor-pointer transition-colors ${
                        evalMetrics.includes(metric)
                          ? 'border-blue-400 bg-blue-50 text-blue-700'
                          : 'border-gray-200 hover:border-gray-300'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={evalMetrics.includes(metric)}
                        onChange={() => toggleMetric(metric)}
                        className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                      />
                      <span className="text-sm">{METRIC_LABELS[metric]}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setShowEvalDialog(false)}
                className="px-4 py-2 text-sm text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                取消
              </button>
              <button
                onClick={handleTriggerEval}
                disabled={submitting}
                className="px-4 py-2 text-sm text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
              >
                {submitting ? '触发中...' : '触发'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// ── Main Page ──────────────────────────────────────────────────────────────

const MLOpsRegistry: React.FC = () => {
  const [activeTab, setActiveTab] = useState(0);

  const tabs = [
    { label: '训练作业', component: <TrainingJobsTab /> },
    { label: '模型注册表', component: <ModelRegistryTab /> },
    { label: '实验对比', component: <ExperimentCompareTab /> },
    { label: '评估中心', component: <EvalCenterTab /> },
  ];

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">MLOps 模型注册表</h1>
        <p className="text-gray-500 text-sm mt-1">模型管理 · 实验追踪 · 训练指标 · 评估中心</p>
      </div>

      {/* Tab Navigation */}
      <div className="border-b border-gray-200 mb-6">
        <nav className="flex gap-0 -mb-px">
          {tabs.map((tab, i) => (
            <button
              key={tab.label}
              onClick={() => setActiveTab(i)}
              className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                activeTab === i
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      {tabs[activeTab].component}
    </ArchLayout>
  );
};

export default MLOpsRegistry;
