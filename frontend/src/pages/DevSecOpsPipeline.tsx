import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import ArchLayout from '../components/ArchLayout';

// ─── Type Definitions ───────────────────────────────────────────────

interface PipelineJob {
  name: string;
  status: 'success' | 'running' | 'failed';
  duration: number;
}

interface PipelineRun {
  id: string;
  status: 'success' | 'running' | 'failed';
  branch: string;
  ref: string;
  created_at: string;
  jobs: PipelineJob[];
}

interface HelmRelease {
  name: string;
  namespace: string;
  chart: string;
  version: number;
  status: string;
  updated_at: string;
}

interface HelmHistoryEntry {
  revision: number;
  updated: string;
  status: string;
  description: string;
}

interface K8sDeployment {
  name: string;
  namespace: string;
  replicas: number;
  ready: number;
  image: string;
  status: string;
}

interface K8sPod {
  name: string;
  status: string;
  restarts: number;
  ip: string;
}

interface ArgoCDApp {
  name: string;
  sync_status: string;
  health_status: string;
  repo: string;
  target_revision: string;
}

interface QualityGate {
  faithfulness: number;
  answer_relevancy: number;
  recall: number;
  precision: number;
  relevancy: number;
}

interface SecurityPolicy {
  trivy_severity: string;
  allowed_cves: string[];
  block_critical: boolean;
}

type TabKey = 'pipeline' | 'helm' | 'k8s' | 'argocd' | 'config';

// ─── Utility ────────────────────────────────────────────────────────

const formatDuration = (seconds: number): string => {
  if (seconds < 60) return `${seconds}s`;
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}m ${s}s`;
};

const formatTime = (iso: string): string => {
  const d = new Date(iso);
  const now = new Date();
  const diff = now.getTime() - d.getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return '刚刚';
  if (mins < 60) return `${mins}分钟前`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}小时前`;
  return d.toLocaleDateString('zh-CN');
};

const StatusBadge: React.FC<{ status: string; colors?: Record<string, string> }> = ({ status, colors }) => {
  const c = colors || {
    success: 'bg-green-100 text-green-800',
    running: 'bg-yellow-100 text-yellow-800',
    failed: 'bg-red-100 text-red-800',
    cancelled: 'bg-gray-100 text-gray-600',
    deployed: 'bg-green-100 text-green-800',
    superseded: 'bg-gray-100 text-gray-600',
    pending: 'bg-yellow-100 text-yellow-800',
    Synced: 'bg-green-100 text-green-800',
    OutOfSync: 'bg-red-100 text-red-800',
    Healthy: 'bg-green-100 text-green-800',
    Degraded: 'bg-red-100 text-red-800',
    Progressing: 'bg-yellow-100 text-yellow-800',
  };
  const cls = c[status] || 'bg-gray-100 text-gray-600';
  return <span className={`text-xs px-2 py-0.5 rounded font-medium ${cls}`}>{status}</span>;
};

const Spinner: React.FC = () => (
  <svg className="animate-spin h-4 w-4 text-blue-500" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
  </svg>
);

// Simple dialog/modal
const Modal: React.FC<{ open: boolean; onClose: () => void; title: string; children: React.ReactNode }> = ({ open, onClose, title, children }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={onClose}>
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg max-h-[80vh] overflow-auto" onClick={e => e.stopPropagation()}>
        <div className="px-5 py-3 border-b border-gray-200 flex items-center justify-between">
          <h3 className="font-semibold text-gray-800">{title}</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-lg leading-none">&times;</button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
};

const ConfirmDialog: React.FC<{ open: boolean; onClose: () => void; onConfirm: () => void; message: string }> = ({ open, onClose, onConfirm, message }) => {
  if (!open) return null;
  return (
    <Modal open={open} onClose={onClose} title="确认操作">
      <p className="text-sm text-gray-600 mb-4">{message}</p>
      <div className="flex justify-end gap-2">
        <button onClick={onClose} className="px-4 py-1.5 text-sm rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50">取消</button>
        <button onClick={() => { onConfirm(); onClose(); }} className="px-4 py-1.5 text-sm rounded-lg bg-red-500 text-white hover:bg-red-600">确认</button>
      </div>
    </Modal>
  );
};

const TABS: { key: TabKey; label: string; icon: string }[] = [
  { key: 'pipeline', label: '流水线管理', icon: '🔄' },
  { key: 'helm', label: 'Helm 发布', icon: '📦' },
  { key: 'k8s', label: 'K8s 资源', icon: '🐳' },
  { key: 'argocd', label: 'ArgoCD', icon: '🎯' },
  { key: 'config', label: '配置管理', icon: '⚙️' },
];

// ─── Tab 1: Pipeline Management ─────────────────────────────────────

const PipelineTab: React.FC = () => {
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState(false);
  const [branch, setBranch] = useState('main');
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchRuns = useCallback(async () => {
    try {
      const { data } = await axios.get('/api/devsecops/pipeline/runs');
      const rawRuns = data.runs || data.pipelines || [];
      setRuns(rawRuns.map((r: any) => ({
        ...r,
        id: String(r.id),
        branch: r.ref || r.branch || 'main',
        jobs: r.jobs || [],
      })));
      setError(null);
    } catch {
      setError('获取流水线运行记录失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchRuns();
    const id = setInterval(fetchRuns, 5000);
    return () => clearInterval(id);
  }, [fetchRuns]);

  const handleTrigger = async () => {
    setTriggering(true);
    try {
      await axios.post('/api/devsecops/pipeline/trigger', { ref: branch });
      fetchRuns();
    } catch {
      setError('触发流水线失败');
    } finally {
      setTriggering(false);
    }
  };

  const handleCancel = async (id: string) => {
    setActionLoading(id);
    try {
      await axios.post(`/api/devsecops/pipeline/${id}/cancel`);
      fetchRuns();
    } catch {
      setError('取消流水线失败');
    } finally {
      setActionLoading(null);
    }
  };

  const handleRerun = async () => {
    setTriggering(true);
    try {
      await axios.post('/api/devsecops/pipeline/trigger', { ref: branch });
      fetchRuns();
    } catch {
      setError('重新运行流水线失败');
    } finally {
      setTriggering(false);
    }
  };

  return (
    <div>
      {/* Toolbar */}
      <div className="flex items-center gap-3 mb-4">
        <button
          onClick={handleTrigger}
          disabled={triggering}
          className="flex items-center gap-2 px-4 py-2 bg-blue-500 text-white text-sm rounded-lg hover:bg-blue-600 disabled:opacity-50"
        >
          {triggering ? <Spinner /> : '▶'}
          运行流水线
        </button>
        <select
          value={branch}
          onChange={e => setBranch(e.target.value)}
          className="px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
        >
          <option value="main">main</option>
          <option value="develop">develop</option>
          <option value="feature/ragas-eval">feature/ragas-eval</option>
          <option value="feature/k8s-scaling">feature/k8s-scaling</option>
        </select>
        {loading && <Spinner />}
      </div>

      {error && <div className="mb-3 px-3 py-2 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>}

      {/* Runs Table */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-600 text-left">
              <th className="px-4 py-2.5 font-medium text-xs">ID</th>
              <th className="px-4 py-2.5 font-medium text-xs">分支</th>
              <th className="px-4 py-2.5 font-medium text-xs">状态</th>
              <th className="px-4 py-2.5 font-medium text-xs">创建时间</th>
              <th className="px-4 py-2.5 font-medium text-xs text-right">操作</th>
            </tr>
          </thead>
          <tbody>
            {runs.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-6 text-center text-gray-400">暂无运行记录</td></tr>
            ) : runs.map(run => (
              <React.Fragment key={run.id}>
                <tr
                  className="border-t border-gray-100 hover:bg-gray-50 cursor-pointer"
                  onClick={() => setExpandedId(expandedId === run.id ? null : run.id)}
                >
                  <td className="px-4 py-2.5 font-mono text-xs">{run.id}</td>
                  <td className="px-4 py-2.5"><span className="text-xs bg-gray-100 px-2 py-0.5 rounded font-mono">{run.branch}</span></td>
                  <td className="px-4 py-2.5"><StatusBadge status={run.status} /></td>
                  <td className="px-4 py-2.5 text-xs text-gray-500">{formatTime(run.created_at)}</td>
                  <td className="px-4 py-2.5 text-right">
                    <div className="flex justify-end gap-1">
                      {run.status === 'running' && (
                        <button
                          onClick={e => { e.stopPropagation(); handleCancel(run.id); }}
                          disabled={actionLoading === run.id}
                          className="px-2 py-0.5 text-xs rounded bg-amber-100 text-amber-700 hover:bg-amber-200 disabled:opacity-50"
                        >
                          {actionLoading === run.id ? <Spinner /> : '取消'}
                        </button>
                      )}
                      <button
                        onClick={e => { e.stopPropagation(); handleRerun(); }}
                        className="px-2 py-0.5 text-xs rounded bg-blue-100 text-blue-700 hover:bg-blue-200"
                      >
                        重跑
                      </button>
                    </div>
                  </td>
                </tr>
                {expandedId === run.id && (
                  <tr className="bg-gray-50">
                    <td colSpan={5} className="px-4 py-3">
                      <div className="text-xs font-medium text-gray-500 mb-2">Job 详情</div>
                      <div className="flex gap-2 flex-wrap">
                        {run.jobs.map(job => (
                          <div key={job.name} className="flex items-center gap-1.5 bg-white border border-gray-200 rounded-lg px-3 py-1.5">
                            <StatusBadge status={job.status} />
                            <span className="text-xs font-medium">{job.name}</span>
                            <span className="text-xs text-gray-400">{formatDuration(job.duration)}</span>
                          </div>
                        ))}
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
  );
};

// ─── Tab 2: Helm Release Management ─────────────────────────────────

const HelmTab: React.FC = () => {
  const [releases, setReleases] = useState<HelmRelease[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Modal states
  const [showUpgrade, setShowUpgrade] = useState(false);
  const [upgradeTarget, setUpgradeTarget] = useState<HelmRelease | null>(null);
  const [upgradeChart, setUpgradeChart] = useState('');
  const [upgradeValues, setUpgradeValues] = useState('{}');
  const [showRollback, setShowRollback] = useState(false);
  const [rollbackTarget, setRollbackTarget] = useState<HelmRelease | null>(null);
  const [rollbackRevision, setRollbackRevision] = useState(1);
  const [history, setHistory] = useState<HelmHistoryEntry[]>([]);
  const [showHistory, setShowHistory] = useState(false);
  const [historyTarget, setHistoryTarget] = useState<HelmRelease | null>(null);
  const [confirmUninstall, setConfirmUninstall] = useState<HelmRelease | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  const fetchReleases = useCallback(async () => {
    try {
      const { data } = await axios.get('/api/devsecops/helm/releases');
      setReleases(data.releases || []);
      setError(null);
    } catch {
      setError('获取 Helm Releases 失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchReleases(); }, [fetchReleases]);

  const handleUpgrade = async () => {
    if (!upgradeTarget) return;
    setActionLoading(true);
    try {
      let valuesObj = {};
      try { valuesObj = JSON.parse(upgradeValues); } catch { /* ignore */ }
      await axios.post(`/api/devsecops/helm/${upgradeTarget.namespace}/${upgradeTarget.name}/upgrade`, {
        chart: upgradeChart,
        values: valuesObj,
      });
      setShowUpgrade(false);
      fetchReleases();
    } catch {
      setError('升级 Release 失败');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRollback = async () => {
    if (!rollbackTarget) return;
    setActionLoading(true);
    try {
      await axios.post(`/api/devsecops/helm/${rollbackTarget.namespace}/${rollbackTarget.name}/rollback`, {
        revision: rollbackRevision,
      });
      setShowRollback(false);
      fetchReleases();
    } catch {
      setError('回滚 Release 失败');
    } finally {
      setActionLoading(false);
    }
  };

  const fetchHistory = async (rel: HelmRelease) => {
    setHistoryTarget(rel);
    setShowHistory(true);
    try {
      const { data } = await axios.get(`/api/devsecops/helm/${rel.namespace}/${rel.name}/history`);
      setHistory(data.history || []);
    } catch {
      setError('获取发布历史失败');
    }
  };

  const handleUninstall = async () => {
    if (!confirmUninstall) return;
    setActionLoading(true);
    try {
      // No uninstall endpoint defined, use a placeholder
      fetchReleases();
    } catch {
      setError('卸载 Release 失败');
    } finally {
      setActionLoading(false);
      setConfirmUninstall(null);
    }
  };

  return (
    <div>
      <div className="flex items-center gap-3 mb-4">
        <button className="flex items-center gap-2 px-4 py-2 bg-blue-500 text-white text-sm rounded-lg hover:bg-blue-600">
          + 安装新 Release
        </button>
        {loading && <Spinner />}
      </div>

      {error && <div className="mb-3 px-3 py-2 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>}

      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-600 text-left">
              <th className="px-4 py-2.5 font-medium text-xs">名称</th>
              <th className="px-4 py-2.5 font-medium text-xs">命名空间</th>
              <th className="px-4 py-2.5 font-medium text-xs">Chart</th>
              <th className="px-4 py-2.5 font-medium text-xs">版本</th>
              <th className="px-4 py-2.5 font-medium text-xs">状态</th>
              <th className="px-4 py-2.5 font-medium text-xs">更新时间</th>
              <th className="px-4 py-2.5 font-medium text-xs text-right">操作</th>
            </tr>
          </thead>
          <tbody>
            {releases.length === 0 ? (
              <tr><td colSpan={7} className="px-4 py-6 text-center text-gray-400">暂无 Release</td></tr>
            ) : releases.map(rel => (
              <tr key={`${rel.namespace}/${rel.name}`} className="border-t border-gray-100 hover:bg-gray-50">
                <td className="px-4 py-2.5 font-mono text-xs font-medium">{rel.name}</td>
                <td className="px-4 py-2.5 text-xs font-mono">{rel.namespace}</td>
                <td className="px-4 py-2.5 text-xs">{rel.chart}</td>
                <td className="px-4 py-2.5 text-xs">v{rel.version}</td>
                <td className="px-4 py-2.5"><StatusBadge status={rel.status} /></td>
                <td className="px-4 py-2.5 text-xs text-gray-500">{formatTime(rel.updated_at)}</td>
                <td className="px-4 py-2.5 text-right">
                  <div className="flex justify-end gap-1">
                    <button onClick={() => { setUpgradeTarget(rel); setUpgradeChart(rel.chart); setUpgradeValues('{}'); setShowUpgrade(true); }} className="px-2 py-0.5 text-xs rounded bg-blue-100 text-blue-700 hover:bg-blue-200">升级</button>
                    <button onClick={() => { setRollbackTarget(rel); setRollbackRevision(Math.max(1, rel.version - 1)); setShowRollback(true); }} className="px-2 py-0.5 text-xs rounded bg-amber-100 text-amber-700 hover:bg-amber-200">回滚</button>
                    <button onClick={() => fetchHistory(rel)} className="px-2 py-0.5 text-xs rounded bg-gray-100 text-gray-700 hover:bg-gray-200">历史</button>
                    <button onClick={() => setConfirmUninstall(rel)} className="px-2 py-0.5 text-xs rounded bg-red-100 text-red-700 hover:bg-red-200">卸载</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Upgrade Modal */}
      <Modal open={showUpgrade} onClose={() => setShowUpgrade(false)} title="升级 Release">
        <div className="space-y-3">
          <div>
            <label className="text-xs font-medium text-gray-600">Chart 路径</label>
            <input value={upgradeChart} onChange={e => setUpgradeChart(e.target.value)} className="w-full mt-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm" placeholder="ehs-0.2.0" />
          </div>
          <div>
            <label className="text-xs font-medium text-gray-600">Values (JSON)</label>
            <textarea value={upgradeValues} onChange={e => setUpgradeValues(e.target.value)} rows={4} className="w-full mt-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm font-mono" placeholder='{"replicas": 3}' />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button onClick={() => setShowUpgrade(false)} className="px-4 py-1.5 text-sm rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50">取消</button>
            <button onClick={handleUpgrade} disabled={actionLoading} className="px-4 py-1.5 text-sm rounded-lg bg-blue-500 text-white hover:bg-blue-600 disabled:opacity-50 flex items-center gap-1">
              {actionLoading && <Spinner />} 确认升级
            </button>
          </div>
        </div>
      </Modal>

      {/* Rollback Modal */}
      <Modal open={showRollback} onClose={() => setShowRollback(false)} title="回滚 Release">
        <div className="space-y-3">
          <p className="text-sm text-gray-600">回滚 <span className="font-mono font-medium">{rollbackTarget?.name}</span> 到指定版本</p>
          <div>
            <label className="text-xs font-medium text-gray-600">目标版本</label>
            <input type="number" min={1} value={rollbackRevision} onChange={e => setRollbackRevision(parseInt(e.target.value) || 1)} className="w-full mt-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button onClick={() => setShowRollback(false)} className="px-4 py-1.5 text-sm rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50">取消</button>
            <button onClick={handleRollback} disabled={actionLoading} className="px-4 py-1.5 text-sm rounded-lg bg-amber-500 text-white hover:bg-amber-600 disabled:opacity-50 flex items-center gap-1">
              {actionLoading && <Spinner />} 确认回滚
            </button>
          </div>
        </div>
      </Modal>

      {/* History Modal */}
      <Modal open={showHistory} onClose={() => setShowHistory(false)} title={`发布历史 - ${historyTarget?.name}`}>
        <div className="space-y-2">
          {history.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-4">暂无历史记录</p>
          ) : (
            <div className="space-y-2">
              {history.map(h => (
                <div key={h.revision} className="flex items-center gap-3 p-2 bg-gray-50 rounded-lg">
                  <span className="text-xs font-mono font-bold text-blue-600 w-16">r{h.revision}</span>
                  <StatusBadge status={h.status} />
                  <span className="text-xs text-gray-500 flex-1">{h.description}</span>
                  <span className="text-xs text-gray-400">{formatTime(h.updated)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </Modal>

      {/* Uninstall Confirm */}
      <ConfirmDialog
        open={!!confirmUninstall}
        onClose={() => setConfirmUninstall(null)}
        onConfirm={handleUninstall}
        message={`确定要卸载 ${confirmUninstall?.namespace}/${confirmUninstall?.name} 吗？此操作不可撤销。`}
      />
    </div>
  );
};

// ─── Tab 3: K8s Resource Management ─────────────────────────────────

const K8sTab: React.FC = () => {
  const [namespace, setNamespace] = useState('default');
  const [deployments, setDeployments] = useState<K8sDeployment[]>([]);
  const [pods, setPods] = useState<K8sPod[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDeployment, setSelectedDeployment] = useState<string | null>(null);

  // Modal states
  const [showScale, setShowScale] = useState(false);
  const [scaleTarget, setScaleTarget] = useState<K8sDeployment | null>(null);
  const [scaleReplicas, setScaleReplicas] = useState(1);
  const [confirmRestart, setConfirmRestart] = useState<{ type: 'deployment' | 'pod'; name: string } | null>(null);
  const [showLogs, setShowLogs] = useState(false);
  const [logsPod, setLogsPod] = useState<K8sPod | null>(null);
  const [logsText, setLogsText] = useState('');
  const [logsLoading, setLogsLoading] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [depRes, podRes] = await Promise.all([
        axios.get(`/api/devsecops/k8s/${namespace}/deployments`),
        axios.get(`/api/devsecops/k8s/${namespace}/pods`),
      ]);
      setDeployments(depRes.data.deployments || []);
      setPods(podRes.data.pods || []);
      setError(null);
    } catch {
      setError('获取 K8s 资源失败');
    } finally {
      setLoading(false);
    }
  }, [namespace]);

  useEffect(() => { fetchData(); }, [fetchData]);

  // Auto-refresh logs
  useEffect(() => {
    if (!autoRefresh || !showLogs || !logsPod) return;
    const id = setInterval(async () => {
      try {
        const { data } = await axios.get(`/api/devsecops/k8s/${namespace}/pods/${logsPod.name}/logs`);
        setLogsText(data.logs || '');
      } catch { /* silent */ }
    }, 3000);
    return () => clearInterval(id);
  }, [autoRefresh, showLogs, logsPod, namespace]);

  const handleScale = async () => {
    if (!scaleTarget) return;
    setActionLoading(true);
    try {
      await axios.post(`/api/devsecops/k8s/${namespace}/deployments/${scaleTarget.name}/scale`, { replicas: scaleReplicas });
      setShowScale(false);
      fetchData();
    } catch {
      setError('扩缩容失败');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRestartDeployment = async (name: string) => {
    setActionLoading(true);
    try {
      await axios.post(`/api/devsecops/k8s/${namespace}/deployments/${name}/restart`);
      fetchData();
    } catch {
      setError('重启 Deployment 失败');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRestartPod = async (name: string) => {
    setActionLoading(true);
    try {
      await axios.post(`/api/devsecops/k8s/${namespace}/pods/${name}/restart`);
      fetchData();
    } catch {
      setError('重启 Pod 失败');
    } finally {
      setActionLoading(false);
    }
  };

  const fetchLogs = async (pod: K8sPod) => {
    setLogsPod(pod);
    setShowLogs(true);
    setLogsLoading(true);
    try {
      const { data } = await axios.get(`/api/devsecops/k8s/${namespace}/pods/${pod.name}/logs`);
      setLogsText(data.logs || '');
    } catch {
      setLogsText('获取日志失败');
    } finally {
      setLogsLoading(false);
    }
  };

  const handleConfirmAction = async () => {
    if (!confirmRestart) return;
    if (confirmRestart.type === 'deployment') {
      await handleRestartDeployment(confirmRestart.name);
    } else {
      await handleRestartPod(confirmRestart.name);
    }
    setConfirmRestart(null);
  };

  return (
    <div>
      {/* Namespace selector */}
      <div className="flex items-center gap-3 mb-4">
        <label className="text-sm font-medium text-gray-600">命名空间</label>
        <select
          value={namespace}
          onChange={e => { setNamespace(e.target.value); setSelectedDeployment(null); }}
          className="px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
        >
          <option value="default">default</option>
          <option value="ehs">ehs</option>
          <option value="kube-system">kube-system</option>
        </select>
        {loading && <Spinner />}
      </div>

      {error && <div className="mb-3 px-3 py-2 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>}

      {/* Deployments Table */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-4">
        <div className="px-4 py-2.5 border-b border-gray-200 font-semibold text-xs text-gray-700">Deployments</div>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-600 text-left">
              <th className="px-4 py-2 font-medium text-xs"></th>
              <th className="px-4 py-2 font-medium text-xs">名称</th>
              <th className="px-4 py-2 font-medium text-xs">副本 (ready/total)</th>
              <th className="px-4 py-2 font-medium text-xs">镜像</th>
              <th className="px-4 py-2 font-medium text-xs">状态</th>
              <th className="px-4 py-2 font-medium text-xs text-right">操作</th>
            </tr>
          </thead>
          <tbody>
            {deployments.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-gray-400">暂无 Deployments</td></tr>
            ) : deployments.map(dep => (
              <tr
                key={dep.name}
                className={`border-t border-gray-100 hover:bg-gray-50 cursor-pointer ${selectedDeployment === dep.name ? 'bg-blue-50' : ''}`}
                onClick={() => setSelectedDeployment(selectedDeployment === dep.name ? null : dep.name)}
              >
                <td className="px-4 py-2 text-xs text-gray-400">{selectedDeployment === dep.name ? '▼' : '▶'}</td>
                <td className="px-4 py-2 font-mono text-xs font-medium">{dep.name}</td>
                <td className="px-4 py-2 text-xs">
                  <span className={`${dep.ready === dep.replicas ? 'text-green-600' : 'text-amber-600'} font-medium`}>
                    {dep.ready}/{dep.replicas}
                  </span>
                </td>
                <td className="px-4 py-2 text-xs font-mono text-gray-500 truncate max-w-[200px]">{dep.image}</td>
                <td className="px-4 py-2"><StatusBadge status={dep.status} /></td>
                <td className="px-4 py-2 text-right">
                  <div className="flex justify-end gap-1">
                    <button
                      onClick={e => { e.stopPropagation(); setScaleTarget(dep); setScaleReplicas(dep.replicas); setShowScale(true); }}
                      className="px-2 py-0.5 text-xs rounded bg-blue-100 text-blue-700 hover:bg-blue-200"
                    >扩缩</button>
                    <button
                      onClick={e => { e.stopPropagation(); setConfirmRestart({ type: 'deployment', name: dep.name }); }}
                      className="px-2 py-0.5 text-xs rounded bg-amber-100 text-amber-700 hover:bg-amber-200"
                    >重启</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pods Table (shown when deployment selected) */}
      {selectedDeployment && (
        <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
          <div className="px-4 py-2.5 border-b border-gray-200 font-semibold text-xs text-gray-700">
            Pods - {selectedDeployment}
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 text-gray-600 text-left">
                <th className="px-4 py-2 font-medium text-xs">名称</th>
                <th className="px-4 py-2 font-medium text-xs">状态</th>
                <th className="px-4 py-2 font-medium text-xs">重启次数</th>
                <th className="px-4 py-2 font-medium text-xs">IP</th>
                <th className="px-4 py-2 font-medium text-xs text-right">操作</th>
              </tr>
            </thead>
            <tbody>
              {pods.length === 0 ? (
                <tr><td colSpan={5} className="px-4 py-6 text-center text-gray-400">暂无 Pods</td></tr>
              ) : pods.filter(p => p.name.startsWith(selectedDeployment)).map(pod => (
                <tr key={pod.name} className="border-t border-gray-100 hover:bg-gray-50">
                  <td className="px-4 py-2 font-mono text-xs">{pod.name}</td>
                  <td className="px-4 py-2"><StatusBadge status={pod.status} /></td>
                  <td className="px-4 py-2 text-xs">{pod.restarts}</td>
                  <td className="px-4 py-2 text-xs font-mono">{pod.ip}</td>
                  <td className="px-4 py-2 text-right">
                    <div className="flex justify-end gap-1">
                      <button onClick={() => fetchLogs(pod)} className="px-2 py-0.5 text-xs rounded bg-green-100 text-green-700 hover:bg-green-200">日志</button>
                      <button onClick={() => setConfirmRestart({ type: 'pod', name: pod.name })} className="px-2 py-0.5 text-xs rounded bg-amber-100 text-amber-700 hover:bg-amber-200">重启</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Scale Modal */}
      <Modal open={showScale} onClose={() => setShowScale(false)} title="扩缩容">
        <div className="space-y-3">
          <p className="text-sm text-gray-600">将 <span className="font-mono font-medium">{scaleTarget?.name}</span> 的副本数调整为</p>
          <input type="number" min={0} max={20} value={scaleReplicas} onChange={e => setScaleReplicas(parseInt(e.target.value) || 0)} className="w-full px-3 py-1.5 border border-gray-300 rounded-lg text-sm" />
          <div className="flex justify-end gap-2 pt-2">
            <button onClick={() => setShowScale(false)} className="px-4 py-1.5 text-sm rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50">取消</button>
            <button onClick={handleScale} disabled={actionLoading} className="px-4 py-1.5 text-sm rounded-lg bg-blue-500 text-white hover:bg-blue-600 disabled:opacity-50 flex items-center gap-1">
              {actionLoading && <Spinner />} 确认
            </button>
          </div>
        </div>
      </Modal>

      {/* Logs Modal */}
      <Modal open={showLogs} onClose={() => { setShowLogs(false); setAutoRefresh(false); }} title={`Pod 日志 - ${logsPod?.name}`}>
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label className="flex items-center gap-2 text-xs text-gray-600">
              <input type="checkbox" checked={autoRefresh} onChange={e => setAutoRefresh(e.target.checked)} />
              自动刷新
            </label>
            {logsLoading && <Spinner />}
          </div>
          <pre className="bg-gray-900 text-green-400 text-xs p-3 rounded-lg overflow-auto max-h-[400px] font-mono whitespace-pre-wrap">
            {logsText || '加载中...'}
          </pre>
        </div>
      </Modal>

      {/* Restart Confirm */}
      <ConfirmDialog
        open={!!confirmRestart}
        onClose={() => setConfirmRestart(null)}
        onConfirm={handleConfirmAction}
        message={`确定要重启 ${confirmRestart?.type === 'deployment' ? 'Deployment' : 'Pod'} ${confirmRestart?.name} 吗？`}
      />
    </div>
  );
};

// ─── Tab 4: ArgoCD Management ───────────────────────────────────────

const ArgoCDTab: React.FC = () => {
  const [apps, setApps] = useState<ArgoCDApp[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [syncing, setSyncing] = useState<string | null>(null);
  const [paused, setPaused] = useState<Record<string, boolean>>({});

  const fetchApps = useCallback(async () => {
    try {
      const { data } = await axios.get('/api/devsecops/argocd/apps');
      setApps(data.apps || []);
      setError(null);
    } catch {
      setError('获取 ArgoCD 应用失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchApps(); }, [fetchApps]);

  const handleSync = async (app: string) => {
    setSyncing(app);
    try {
      await axios.post(`/api/devsecops/argocd/${app}/sync`);
      fetchApps();
    } catch {
      setError('同步应用失败');
    } finally {
      setSyncing(null);
    }
  };

  const togglePause = (app: string) => {
    setPaused(prev => ({ ...prev, [app]: !prev[app] }));
  };

  return (
    <div>
      {loading && <div className="flex items-center gap-2 mb-4"><Spinner /> <span className="text-sm text-gray-500">加载中...</span></div>}
      {error && <div className="mb-3 px-3 py-2 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {apps.length === 0 ? (
          <div className="col-span-2 bg-white rounded-xl shadow border border-gray-200 p-8 text-center text-gray-400">暂无 ArgoCD 应用</div>
        ) : apps.map(app => (
          <div key={app.name} className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
              <span className="font-semibold text-sm text-gray-800 font-mono">{app.name}</span>
              <div className="flex gap-1.5">
                <StatusBadge status={app.sync_status} />
                <StatusBadge status={app.health_status} />
              </div>
            </div>
            <div className="p-4 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="text-gray-500">仓库</span>
                <span className="font-mono text-gray-700">{app.repo}</span>
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className="text-gray-500">目标版本</span>
                <span className="font-mono text-gray-700 bg-gray-100 px-2 py-0.5 rounded">{app.target_revision}</span>
              </div>
              <div className="flex items-center gap-2 pt-2">
                <button
                  onClick={() => handleSync(app.name)}
                  disabled={syncing === app.name}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg bg-blue-500 text-white hover:bg-blue-600 disabled:opacity-50"
                >
                  {syncing === app.name ? <Spinner /> : '🔄'}
                  {syncing === app.name ? '同步中...' : '同步'}
                </button>
                <button
                  onClick={() => togglePause(app.name)}
                  className={`px-3 py-1.5 text-xs rounded-lg ${paused[app.name] ? 'bg-gray-200 text-gray-600' : 'bg-green-100 text-green-700'} hover:opacity-80`}
                >
                  {paused[app.name] ? '▶ 恢复' : '⏸ 暂停'}
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// ─── Tab 5: Configuration Management ────────────────────────────────

const ConfigTab: React.FC = () => {
  const [qualityGate, setQualityGate] = useState<QualityGate>({
    faithfulness: 0.7,
    answer_relevancy: 0.6,
    recall: 0.6,
    precision: 0.8,
    relevancy: 0.7,
  });
  const [securityPolicy, setSecurityPolicy] = useState<SecurityPolicy>({
    trivy_severity: 'CRITICAL',
    allowed_cves: [],
    block_critical: true,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [cveInput, setCveInput] = useState('');

  const fetchConfig = useCallback(async () => {
    try {
      const [qg, sp] = await Promise.all([
        axios.get('/api/devsecops/quality-gate'),
        axios.get('/api/devsecops/security-policy'),
      ]);
      setQualityGate(qg.data);
      setSecurityPolicy(sp.data);
      setCveInput((sp.data.allowed_cves || []).join(', '));
      setError(null);
    } catch {
      setError('获取配置失败，使用默认值');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchConfig(); }, [fetchConfig]);

  const handleSaveQualityGate = async () => {
    setSaving('quality');
    try {
      await axios.put('/api/devsecops/quality-gate', qualityGate);
      setSavedMsg('质量门禁已保存');
      setTimeout(() => setSavedMsg(null), 3000);
    } catch {
      setError('保存质量门禁失败');
    } finally {
      setSaving(null);
    }
  };

  const handleSaveSecurityPolicy = async () => {
    setSaving('security');
    try {
      const allowed = cveInput.split(',').map(s => s.trim()).filter(Boolean);
      await axios.put('/api/devsecops/security-policy', {
        ...securityPolicy,
        allowed_cves: allowed,
      });
      setSavedMsg('安全策略已保存');
      setTimeout(() => setSavedMsg(null), 3000);
    } catch {
      setError('保存安全策略失败');
    } finally {
      setSaving(null);
    }
  };

  const qgFields: { key: keyof QualityGate; label: string }[] = [
    { key: 'faithfulness', label: 'Faithfulness' },
    { key: 'answer_relevancy', label: 'Answer Relevancy' },
    { key: 'recall', label: 'Recall' },
    { key: 'precision', label: 'Precision' },
    { key: 'relevancy', label: 'Relevancy' },
  ];

  return (
    <div className="space-y-6">
      {error && <div className="px-3 py-2 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>}
      {savedMsg && <div className="px-3 py-2 bg-green-50 text-green-700 text-sm rounded-lg">{savedMsg}</div>}
      {loading && <div className="flex items-center gap-2"><Spinner /> <span className="text-sm text-gray-500">加载配置...</span></div>}

      {/* Quality Gate */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
        <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
          <span className="font-semibold text-sm text-gray-700">质量门禁阈值</span>
          <button
            onClick={handleSaveQualityGate}
            disabled={saving === 'quality'}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg bg-blue-500 text-white hover:bg-blue-600 disabled:opacity-50"
          >
            {saving === 'quality' && <Spinner />}
            保存
          </button>
        </div>
        <div className="p-4 space-y-4">
          {qgFields.map(f => (
            <div key={f.key} className="flex items-center gap-4">
              <label className="text-sm text-gray-600 w-40 shrink-0">{f.label}</label>
              <input
                type="range"
                min={0}
                max={1}
                step={0.05}
                value={qualityGate[f.key]}
                onChange={e => setQualityGate(prev => ({ ...prev, [f.key]: parseFloat(e.target.value) }))}
                className="flex-1 accent-blue-500"
              />
              <span className="text-sm font-mono font-bold w-12 text-right">{qualityGate[f.key].toFixed(2)}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Security Policy */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
        <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
          <span className="font-semibold text-sm text-gray-700">安全策略</span>
          <button
            onClick={handleSaveSecurityPolicy}
            disabled={saving === 'security'}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg bg-blue-500 text-white hover:bg-blue-600 disabled:opacity-50"
          >
            {saving === 'security' && <Spinner />}
            保存
          </button>
        </div>
        <div className="p-4 space-y-4">
          <div className="flex items-center gap-4">
            <label className="text-sm text-gray-600 w-40 shrink-0">Trivy 严重级别</label>
            <select
              value={securityPolicy.trivy_severity}
              onChange={e => setSecurityPolicy(prev => ({ ...prev, trivy_severity: e.target.value }))}
              className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm bg-white"
            >
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
            </select>
          </div>
          <div className="flex items-center gap-4">
            <label className="text-sm text-gray-600 w-40 shrink-0">允许 CVE 列表</label>
            <input
              value={cveInput}
              onChange={e => setCveInput(e.target.value)}
              className="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm font-mono"
              placeholder="CVE-2024-0001, CVE-2024-0002"
            />
          </div>
          <div className="flex items-center gap-4">
            <label className="text-sm text-gray-600 w-40 shrink-0">阻塞 CRITICAL 漏洞</label>
            <button
              onClick={() => setSecurityPolicy(prev => ({ ...prev, block_critical: !prev.block_critical }))}
              className={`w-10 h-5 rounded-full transition-colors ${securityPolicy.block_critical ? 'bg-blue-500' : 'bg-gray-300'}`}
            >
              <span className={`block w-4 h-4 rounded-full bg-white shadow transition-transform mt-0.5 ${securityPolicy.block_critical ? 'translate-x-5' : 'translate-x-0.5'}`} />
            </button>
            <span className="text-xs text-gray-500">{securityPolicy.block_critical ? '已开启' : '已关闭'}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

// ─── Main Component ─────────────────────────────────────────────────

const DevSecOpsPipeline: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabKey>('pipeline');

  const renderTab = () => {
    switch (activeTab) {
      case 'pipeline': return <PipelineTab />;
      case 'helm': return <HelmTab />;
      case 'k8s': return <K8sTab />;
      case 'argocd': return <ArgoCDTab />;
      case 'config': return <ConfigTab />;
    }
  };

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">DevSecOps 流水线</h1>
        <p className="text-gray-500 text-sm mt-1">CI/CD · Helm · K8s · ArgoCD · 质量门禁 · 安全策略</p>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-gray-100 rounded-lg p-1 mb-6 overflow-x-auto">
        {TABS.map(tab => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`flex items-center gap-1.5 px-4 py-2 rounded-md text-sm font-medium transition-colors whitespace-nowrap ${
              activeTab === tab.key ? 'bg-white shadow text-gray-900' : 'text-gray-500 hover:text-gray-700'
            }`}
          >
            <span>{tab.icon}</span>
            <span>{tab.label}</span>
          </button>
        ))}
      </div>

      {renderTab()}
    </ArchLayout>
  );
};

export default DevSecOpsPipeline;
