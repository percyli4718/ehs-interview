import React, { useState, useEffect } from 'react';
import axios from 'axios';
import ArchLayout from '../components/ArchLayout';

// ─── Type Definitions ───────────────────────────────────────────────

interface Pod {
  name: string;
  namespace: string;
  status: string;
  restarts: number;
  age: string;
  cpu: string;
  memory: string;
  containers: number;
  labels: Record<string, string>;
}

interface K8sResource {
  service: string;
  cpuRequest: string;
  cpuLimit: string;
  memoryRequest: string;
  memoryLimit: string;
  replicas: number;
  port: string;
}

interface DirTreeNode {
  name: string;
  type: string;
  children?: DirTreeNode[];
}

interface K8sResponse {
  pods: Pod[];
  resources: K8sResource[];
  dir_tree: DirTreeNode[];
}

type TabType = 'pods' | 'resources' | 'files';

// ─── Main Component ─────────────────────────────────────────────────

const ArchK8s: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabType>('pods');
  const [expandedPod, setExpandedPod] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [pods, setPods] = useState<Pod[]>([]);
  const [resources, setResources] = useState<K8sResource[]>([]);
  const [dirTree, setDirTree] = useState<DirTreeNode[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await axios.get<K8sResponse>('/api/infra/k8s');
        setPods(res.data.pods);
        setResources(res.data.resources);
        setDirTree(res.data.dir_tree);
      } catch (err) {
        setError(`Failed to load K8s data: ${err instanceof Error ? err.message : 'Unknown error'}`);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const filteredPods = statusFilter === 'all'
    ? pods
    : pods.filter(p => p.status === statusFilter);

  const tabs: { id: TabType; label: string; icon: string }[] = [
    { id: 'pods', label: 'Pod 状态', icon: '📦' },
    { id: 'resources', label: '资源规划', icon: '📊' },
    { id: 'files', label: '配置目录', icon: '📁' },
  ];

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">K8s 部署仪表盘</h1>
        <p className="text-gray-500 text-sm mt-1">K3s 本地轻量级部署 · 共 {pods.length} 个 Pod · {pods.filter(p => p.status === 'Running').length} 运行中</p>
      </div>

      {error && (
        <div className="mb-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
          <button onClick={() => setError(null)} className="ml-3 text-red-500 hover:text-red-700">关闭</button>
        </div>
      )}

      {loading ? (
        <div className="text-center py-20 text-gray-400 text-sm">加载中...</div>
      ) : (
        <>
          {/* Tabs */}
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

          {activeTab === 'pods' && (
            <div>
              {/* Status filter */}
              <div className="flex gap-2 mb-4">
                {['all', 'Running', 'Pending', 'CrashLoopBackOff'].map(status => (
                  <button
                    key={status}
                    onClick={() => setStatusFilter(status)}
                    className={`px-3 py-1 rounded-md text-xs font-medium ${
                      statusFilter === status ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-500'
                    }`}
                  >
                    {status === 'all' ? `全部 (${pods.length})` : `${status} (${pods.filter(p => p.status === status).length})`}
                  </button>
                ))}
              </div>

              {/* Pod Table */}
              <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 text-gray-600 text-left">
                      <th className="px-4 py-3 font-medium">Pod 名称</th>
                      <th className="px-4 py-3 font-medium">状态</th>
                      <th className="px-4 py-3 font-medium">重启</th>
                      <th className="px-4 py-3 font-medium">CPU</th>
                      <th className="px-4 py-3 font-medium">内存</th>
                      <th className="px-4 py-3 font-medium">容器</th>
                      <th className="px-4 py-3 font-medium">运行时间</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredPods.map(pod => {
                      const cpuPercent = parsePercent(pod.cpu);
                      const memPercent = parseMemPercent(pod.memory);
                      return (
                        <React.Fragment key={pod.name}>
                          <tr
                            className={`border-t cursor-pointer hover:bg-gray-50 ${expandedPod === pod.name ? 'bg-blue-50' : ''}`}
                            onClick={() => setExpandedPod(expandedPod === pod.name ? null : pod.name)}
                          >
                            <td className="px-4 py-2.5 font-mono text-xs">{pod.name}</td>
                            <td className="px-4 py-2.5">
                              <StatusBadge status={pod.status} />
                            </td>
                            <td className="px-4 py-2.5 text-gray-600">{pod.restarts}</td>
                            <td className="px-4 py-2.5">
                              <ResourceBar value={cpuPercent} label={pod.cpu} />
                            </td>
                            <td className="px-4 py-2.5">
                              <ResourceBar value={memPercent} label={pod.memory} />
                            </td>
                            <td className="px-4 py-2.5 text-gray-600">{pod.containers}/2</td>
                            <td className="px-4 py-2.5 text-gray-600">{pod.age}</td>
                          </tr>
                          {expandedPod === pod.name && (
                            <tr className="bg-gray-50">
                              <td colSpan={7} className="px-4 py-3">
                                <PodDetail pod={pod} />
                              </td>
                            </tr>
                          )}
                        </React.Fragment>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {activeTab === 'resources' && (
            <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50 text-gray-600 text-left">
                    <th className="px-4 py-3 font-medium">服务</th>
                    <th className="px-4 py-3 font-medium">CPU Request</th>
                    <th className="px-4 py-3 font-medium">CPU Limit</th>
                    <th className="px-4 py-3 font-medium">内存 Request</th>
                    <th className="px-4 py-3 font-medium">内存 Limit</th>
                    <th className="px-4 py-3 font-medium text-center">副本</th>
                    <th className="px-4 py-3 font-medium text-center">端口</th>
                  </tr>
                </thead>
                <tbody>
                  {resources.map(r => (
                    <tr key={r.service} className="border-t hover:bg-gray-50">
                      <td className="px-4 py-2.5 font-medium">{r.service}</td>
                      <td className="px-4 py-2.5 font-mono text-xs">{r.cpuRequest}</td>
                      <td className="px-4 py-2.5 font-mono text-xs">{r.cpuLimit}</td>
                      <td className="px-4 py-2.5 font-mono text-xs">{r.memoryRequest}</td>
                      <td className="px-4 py-2.5 font-mono text-xs">{r.memoryLimit}</td>
                      <td className="px-4 py-2.5 text-center">{r.replicas}</td>
                      <td className="px-4 py-2.5 text-center font-mono text-xs">{r.port}</td>
                    </tr>
                  ))}
                  <tr className="border-t bg-blue-50 font-bold">
                    <td className="px-4 py-2.5">总计</td>
                    <td className="px-4 py-2.5" colSpan={3}>~3.5 cores</td>
                    <td className="px-4 py-2.5" colSpan={2}>~6-8 GB</td>
                    <td className="px-4 py-2.5 text-center">{resources.reduce((a, r) => a + r.replicas, 0)} 副本</td>
                    <td className="px-4 py-2.5"></td>
                  </tr>
                </tbody>
              </table>
            </div>
          )}

          {activeTab === 'files' && (
            <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
              <DirTreeNodeComponent nodes={dirTree} depth={0} />
            </div>
          )}
        </>
      )}
    </ArchLayout>
  );
};

// ─── Sub-Components ─────────────────────────────────────────────────

const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const colors: Record<string, string> = {
    Running: 'bg-green-100 text-green-700',
    Pending: 'bg-yellow-100 text-yellow-700',
    CrashLoopBackOff: 'bg-red-100 text-red-700',
    Terminating: 'bg-gray-100 text-gray-700',
  };
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${colors[status] || 'bg-gray-100'}`}>
      {status}
    </span>
  );
};

const ResourceBar: React.FC<{ value: number; label: string }> = ({ value, label }) => {
  const color = value < 60 ? 'bg-green-500' : value < 80 ? 'bg-amber-500' : 'bg-red-500';
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-2 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.min(value, 100)}%` }} />
      </div>
      <span className="text-xs text-gray-600 font-mono">{label}</span>
    </div>
  );
};

const PodDetail: React.FC<{ pod: { name: string; namespace: string; labels: Record<string, string>; containers: number } }> = ({ pod }) => (
  <div className="space-y-3 text-xs">
    <div className="grid grid-cols-2 gap-4">
      <div>
        <span className="text-gray-500">命名空间:</span> <code className="bg-gray-100 px-1 rounded">{pod.namespace}</code>
      </div>
      <div>
        <span className="text-gray-500">容器数:</span> <span className="font-medium">{pod.containers}/2 (含 Sidecar)</span>
      </div>
    </div>
    <div>
      <span className="text-gray-500">标签:</span>
      <div className="flex flex-wrap gap-1 mt-1">
        {Object.entries(pod.labels).map(([k, v]) => (
          <span key={k} className="bg-blue-50 text-blue-700 px-2 py-0.5 rounded text-xs">
            {k}={v}
          </span>
        ))}
      </div>
    </div>
    <div>
      <span className="text-gray-500">Sidecar 注入:</span>
      <span className="text-green-600 font-medium ml-1">✅ Istio Sidecar (Envoy) 已注入</span>
    </div>
  </div>
);

const DirTreeNodeComponent: React.FC<{ nodes: DirTreeNode[]; depth: number }> = ({ nodes, depth }) => {
  const [openDirs, setOpenDirs] = useState<Record<string, boolean>>({});

  // Auto-expand first level
  useEffect(() => {
    if (nodes.length > 0) {
      const initial: Record<string, boolean> = {};
      nodes.forEach(n => { if (n.type === 'dir') initial[n.name] = true; });
      setOpenDirs(initial);
    }
  }, [nodes]);

  return (
    <div className="font-mono text-sm">
      {nodes.map(node => {
        const isOpen = openDirs[node.name];
        if (node.type === 'dir') {
          return (
            <div key={node.name} style={{ paddingLeft: `${depth * 16}px` }}>
              <button
                onClick={() => setOpenDirs(prev => ({ ...prev, [node.name]: !prev[node.name] }))}
                className="flex items-center gap-1 text-gray-700 hover:text-blue-600 py-1"
              >
                <span className="text-gray-400">{isOpen ? '▼' : '▶'}</span>
                <span className="text-amber-600">📁</span>
                <span>{node.name}</span>
              </button>
              {isOpen && node.children && (
                <DirTreeNodeComponent nodes={node.children} depth={depth + 1} />
              )}
            </div>
          );
        }
        return (
          <div key={node.name} style={{ paddingLeft: `${depth * 16}px` }} className="flex items-center gap-2 py-0.5 text-gray-600">
            <span className="text-blue-500">📄</span>
            <span>{node.name}</span>
          </div>
        );
      })}
    </div>
  );
};

function parsePercent(cpuStr: string): number {
  const match = cpuStr.match(/(\d+)/);
  if (!match) return 0;
  const val = parseInt(match[1]);
  if (cpuStr.includes('m')) return Math.round((val / 2000) * 100);
  return Math.round((val / 2) * 100);
}

function parseMemPercent(memStr: string): number {
  const match = memStr.match(/(\d+\.?\d*)([GMi]*)/);
  if (!match) return 0;
  let mb = parseFloat(match[1]);
  if (match[2] === 'G' || match[2] === 'Gi') mb *= 1024;
  const limit = memStr.includes('1.8Gi') ? 4096 : memStr.includes('1Gi') ? 2048 : memStr.includes('512Mi') ? 1024 : 4096;
  return Math.round((mb / limit) * 100);
}

export default ArchK8s;
