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

// Backend returns expanded resource data
interface K8sResourceDetail {
  name: string;
  type: string;
  replicas: string;
  status: string;
  cpu_req: string;
  cpu_lim: string;
  mem_req: string;
  mem_lim: string;
  storage: string;
  gpu: string;
  port: string;
}

interface DirTreeNode {
  name: string;
  type: 'dir' | 'file';
  children?: DirTreeNode[];
  content_preview?: string;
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
  const [resources, setResources] = useState<K8sResourceDetail[]>([]);
  const [dirTree, setDirTree] = useState<DirTreeNode[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<{ name: string; content: string } | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await axios.get<K8sResponse>('/api/infra/k8s');
        setPods(res.data.pods || []);
        setDirTree(res.data.dir_tree || []);
        const backendResources = (res.data.resources as unknown as K8sResourceDetail[]) || [];
        if (backendResources.length > 0 && backendResources[0]?.cpu_req) {
          setResources(backendResources);
        } else {
          const fallback = (Array.isArray(res.data.resources)
            ? (res.data.resources as K8sResource[])
            : []
          ).map(r => ({
            name: r.service, type: 'Deployment', replicas: `${r.replicas}/${r.replicas}`,
            status: 'Ready', cpu_req: r.cpuRequest, cpu_lim: r.cpuLimit,
            mem_req: r.memoryRequest, mem_lim: r.memoryLimit,
            storage: '0', gpu: '0', port: r.port,
          }));
          setResources(fallback);
        }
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

  // Count files in tree
  const countFiles = (nodes: DirTreeNode[]): number => {
    let count = 0;
    for (const n of nodes) {
      if (n.type === 'file') count++;
      if (n.children) count += countFiles(n.children);
    }
    return count;
  };

  // Calculate cluster totals
  const totalCpuReq = resources.reduce((sum, r) => {
    const match = r.cpu_req.match(/(\d+)/);
    if (!match) return sum;
    const val = parseInt(match[1]);
    return sum + (r.cpu_req.includes('m') ? val : val * 1000);
  }, 0);
  const totalMemReqMi = resources.reduce((sum, r) => {
    const match = r.mem_req.match(/(\d+\.?\d*)([GMi]*)/);
    if (!match) return sum;
    let mb = parseFloat(match[1]);
    if (match[2] === 'G' || match[2] === 'Gi') mb *= 1024;
    return sum + mb;
  }, 0);
  const totalStorage = resources.reduce((sum, r) => {
    if (r.storage === '0') return sum;
    const match = r.storage.match(/(\d+)/);
    return sum + (match ? parseInt(match[1]) : 0);
  }, 0);
  const gpuCount = resources.filter(r => r.gpu !== '0').length;
  const totalReplicas = resources.reduce((sum, r) => {
    const parts = r.replicas.split('/');
    return sum + (parts.length > 1 ? parseInt(parts[0]) : 0);
  }, 0);

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">K8s 部署仪表盘</h1>
        <p className="text-gray-500 text-sm mt-1">K3s 本地轻量级部署 · 共 {pods.length} 个 Pod · {pods.filter(p => p.status === 'Running').length} 运行中 · {countFiles(dirTree)} 个配置文件</p>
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
            <div>
              {/* Resource planning table */}
              <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-6">
                <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
                  <h3 className="text-sm font-semibold text-gray-700">服务资源规划</h3>
                  <p className="text-xs text-gray-500 mt-0.5">CPU/内存 Request &amp; Limit · 存储 PVC · GPU 配置</p>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="bg-gray-50 text-gray-600 text-left border-b">
                        <th className="px-3 py-2 font-medium">服务</th>
                        <th className="px-3 py-2 font-medium">类型</th>
                        <th className="px-3 py-2 font-medium">副本</th>
                        <th className="px-3 py-2 font-medium">CPU Request</th>
                        <th className="px-3 py-2 font-medium">CPU Limit</th>
                        <th className="px-3 py-2 font-medium">内存 Request</th>
                        <th className="px-3 py-2 font-medium">内存 Limit</th>
                        <th className="px-3 py-2 font-medium text-center">存储 (PVC)</th>
                        <th className="px-3 py-2 font-medium text-center">GPU</th>
                        <th className="px-3 py-2 font-medium text-center">端口</th>
                      </tr>
                    </thead>
                    <tbody>
                      {resources.map(r => (
                        <tr key={r.name} className="border-b hover:bg-gray-50">
                          <td className="px-3 py-2 font-medium">{r.name.replace(/^ehs-/, '')}</td>
                          <td className="px-3 py-2">
                            <span className={`text-xs px-2 py-0.5 rounded ${
                              r.type === 'StatefulSet' ? 'bg-purple-50 text-purple-700' : 'bg-blue-50 text-blue-700'
                            }`}>{r.type}</span>
                          </td>
                          <td className="px-3 py-2 text-center text-xs">{r.replicas}</td>
                          <td className="px-3 py-2 font-mono text-xs">{r.cpu_req}</td>
                          <td className="px-3 py-2 font-mono text-xs">{r.cpu_lim}</td>
                          <td className="px-3 py-2 font-mono text-xs">{r.mem_req}</td>
                          <td className="px-3 py-2 font-mono text-xs">{r.mem_lim}</td>
                          <td className="px-3 py-2 text-center font-mono text-xs">
                            {r.storage !== '0' ? (
                              <span className="bg-amber-50 text-amber-700 px-2 py-0.5 rounded">{r.storage}</span>
                            ) : (
                              <span className="text-gray-400">--</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-center font-mono text-xs">
                            {r.gpu !== '0' ? (
                              <span className="bg-green-50 text-green-700 px-2 py-0.5 rounded">{r.gpu}</span>
                            ) : (
                              <span className="text-gray-400">--</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-center font-mono text-xs">{r.port}</td>
                        </tr>
                      ))}
                      {/* Cluster resource summary */}
                      <tr className="border-t-2 border-blue-200 bg-blue-50 font-semibold text-xs">
                        <td className="px-3 py-2.5" colSpan={2}>集群总计</td>
                        <td className="px-3 py-2.5 text-center">{totalReplicas} 副本</td>
                        <td className="px-3 py-2.5 font-mono">~{totalCpuReq}m CPU</td>
                        <td className="px-3 py-2.5 font-mono">({resources.length} 服务)</td>
                        <td className="px-3 py-2.5 font-mono">~{totalMemReqMi >= 1024 ? `${(totalMemReqMi / 1024).toFixed(1)} Gi` : `${totalMemReqMi} Mi`} RAM</td>
                        <td className="px-3 py-2.5 font-mono"></td>
                        <td className="px-3 py-2.5 text-center font-mono">{totalStorage > 0 ? `${totalStorage} Gi` : '--'}</td>
                        <td className="px-3 py-2.5 text-center font-mono">{gpuCount} 卡</td>
                        <td className="px-3 py-2.5"></td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Quick resource cards */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
                  <div className="text-xs text-gray-500">CPU 总 Request</div>
                  <div className="text-2xl font-bold text-gray-800 mt-1">{totalCpuReq}m</div>
                  <div className="text-xs text-gray-400 mt-1">≈ {(totalCpuReq / 1000).toFixed(1)} 核</div>
                </div>
                <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
                  <div className="text-xs text-gray-500">内存总 Request</div>
                  <div className="text-2xl font-bold text-gray-800 mt-1">{totalMemReqMi >= 1024 ? `${(totalMemReqMi / 1024).toFixed(1)} Gi` : `${totalMemReqMi} Mi`}</div>
                  <div className="text-xs text-gray-400 mt-1">{resources.length} 服务合计</div>
                </div>
                <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
                  <div className="text-xs text-gray-500">持久化存储</div>
                  <div className="text-2xl font-bold text-gray-800 mt-1">{totalStorage > 0 ? `${totalStorage} Gi` : '0'}</div>
                  <div className="text-xs text-gray-400 mt-1">{resources.filter(r => r.storage !== '0').length} 个 PVC</div>
                </div>
                <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
                  <div className="text-xs text-gray-500">GPU 配置</div>
                  <div className="text-2xl font-bold text-gray-800 mt-1">{gpuCount > 0 ? `${gpuCount} 卡` : '无'}</div>
                  <div className="text-xs text-gray-400 mt-1">NVIDIA T4 16G</div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'files' && (
            <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
              <DirTreeNodeComponent nodes={dirTree} depth={0} onFileClick={(name, content) => setSelectedFile({ name, content })} />
            </div>
          )}
        </>
      )}

      {/* Config file preview modal */}
      {selectedFile && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4" onClick={() => setSelectedFile(null)}>
          <div className="bg-white rounded-xl shadow-2xl max-w-3xl w-full max-h-[80vh] flex flex-col" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200">
              <div className="flex items-center gap-2">
                <span className="text-blue-500">📄</span>
                <h3 className="font-semibold text-gray-800">{selectedFile.name}</h3>
              </div>
              <button
                onClick={() => setSelectedFile(null)}
                className="text-gray-400 hover:text-gray-600 text-lg leading-none"
              >
                ×
              </button>
            </div>
            <div className="p-4 overflow-auto flex-1">
              <pre className="text-xs font-mono bg-gray-50 border border-gray-200 rounded-lg p-4 whitespace-pre-wrap leading-relaxed text-gray-700">
                {selectedFile.content}
              </pre>
            </div>
            <div className="px-4 py-2 border-t border-gray-100 text-xs text-gray-400">
              YAML 内容预览 · 生产环境可使用 <code className="bg-gray-100 px-1 rounded">kubectl apply -f</code> 部署
            </div>
          </div>
        </div>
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

const DirTreeNodeComponent: React.FC<{ nodes: DirTreeNode[]; depth: number; onFileClick: (name: string, content: string) => void }> = ({ nodes, depth, onFileClick }) => {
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
                <DirTreeNodeComponent nodes={node.children} depth={depth + 1} onFileClick={onFileClick} />
              )}
            </div>
          );
        }
        return (
          <div key={node.name} style={{ paddingLeft: `${depth * 16}px` }} className="flex items-center gap-2 py-0.5">
            <button
              onClick={() => node.content_preview && onFileClick(node.name, node.content_preview)}
              className={`flex items-center gap-2 text-gray-600 hover:text-blue-600 transition-colors ${
                node.content_preview ? 'cursor-pointer' : 'cursor-default'
              }`}
              title={node.content_preview ? '点击查看 YAML 预览' : ''}
            >
              <span className="text-blue-500">📄</span>
              <span>{node.name}</span>
              {node.content_preview && (
                <span className="text-gray-400 text-xs hover:text-blue-500">🔍</span>
              )}
            </button>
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
