import React, { useState } from 'react';
import ArchLayout from '../components/ArchLayout';

type ViewMode = 'compare' | 'target';

const ArchCompare: React.FC = () => {
  const [viewMode, setViewMode] = useState<ViewMode>('compare');

  return (
    <ArchLayout>
      <div className="mb-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-800">架构对比</h1>
            <p className="text-gray-500 text-sm mt-1">Docker Compose → Istio + K8s 演进路线</p>
          </div>
          <div className="flex gap-2 bg-gray-100 rounded-lg p-1">
            <button
              onClick={() => setViewMode('compare')}
              className={`px-4 py-1.5 rounded-md text-sm font-medium transition-colors ${
                viewMode === 'compare' ? 'bg-white shadow text-gray-900' : 'text-gray-500'
              }`}
            >
              对比模式
            </button>
            <button
              onClick={() => setViewMode('target')}
              className={`px-4 py-1.5 rounded-md text-sm font-medium transition-colors ${
                viewMode === 'target' ? 'bg-white shadow text-gray-900' : 'text-gray-500'
              }`}
            >
              目标架构
            </button>
          </div>
        </div>
      </div>

      {viewMode === 'compare' ? (
        <div className="grid grid-cols-2 gap-6">
          <CurrentArchitecture />
          <TargetArchitecture />
        </div>
      ) : (
        <TargetArchitecture />
      )}
    </ArchLayout>
  );
};

const CurrentArchitecture: React.FC = () => (
  <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
    <div className="bg-gray-700 text-white px-5 py-3 font-semibold text-sm">当前架构 (Docker Compose)</div>
    <div className="p-5 space-y-3">
      <div className="text-center text-sm font-medium text-gray-700">用户请求</div>
      <ArchitectureNode label="Nginx :80" color="bg-blue-500" />
      <Arrow label="代理 /api →" />
      <ArchitectureNode label="Java Backend :8080" color="bg-orange-500" />
      <Arrow label="gRPC →" />
      <ArchitectureNode label="Python AI :8000" color="bg-green-500" />
      <Arrow label="三路召回 →" />
      <div className="flex justify-center gap-2">
        <MiniNode label="ES" color="bg-purple-500" />
        <MiniNode label="Milvus" color="bg-red-500" />
        <MiniNode label="Neo4j" color="bg-cyan-500" />
      </div>
      <div className="text-center text-gray-400 text-xs mt-3 italic">无流量控制 · 无可观测性 · 无 K8s</div>
    </div>
  </div>
);

const TargetArchitecture: React.FC = () => (
  <div className="bg-white rounded-xl shadow border border-blue-200 overflow-hidden">
    <div className="bg-blue-600 text-white px-5 py-3 font-semibold text-sm">目标架构 (Istio + K8s + 监控)</div>
    <div className="p-5 space-y-3">
      <div className="text-center text-sm font-medium text-gray-700">用户请求</div>
      <ArchitectureNode label="Istio Gateway + Ingress" color="bg-blue-500" />
      <Arrow label="VirtualService 路由" />
      <div className="grid grid-cols-3 gap-3">
        <ArchitectureNode label="Java Backend" sub="Sidecar Envoy" color="bg-orange-500" small />
        <ArchitectureNode label="Python AI" sub="Sidecar Envoy" color="bg-green-500" small />
        <ArchitectureNode label="Frontend" sub="Sidecar Envoy" color="bg-amber-500" small />
      </div>
      <Arrow label="mTLS 安全通信" />
      <div className="flex justify-center gap-2 flex-wrap">
        <MiniNode label="ES" color="bg-purple-500" />
        <MiniNode label="Milvus" color="bg-red-500" />
        <MiniNode label="Neo4j" color="bg-cyan-500" />
        <MiniNode label="PG" color="bg-gray-500" />
        <MiniNode label="Redis" color="bg-red-600" />
      </div>
      <div className="text-center text-green-700 text-xs mt-3 font-medium">Prometheus 采集 + Grafana 展示 + LangFuse 追踪</div>
    </div>
  </div>
);

const ArchitectureNode: React.FC<{ label: string; sub?: string; color: string; small?: boolean }> = ({ label, sub, color, small }) => (
  <div className={`${color} text-white text-center py-2 rounded-lg ${small ? 'text-xs' : 'text-sm'} shadow`}>
    <div className="font-medium">{label}</div>
    {sub && <div className="text-xs opacity-80 mt-0.5">{sub}</div>}
  </div>
);

const MiniNode: React.FC<{ label: string; color: string }> = ({ label, color }) => (
  <span className={`${color} text-white px-2.5 py-1 rounded text-xs font-medium`}>{label}</span>
);

const Arrow: React.FC<{ label: string }> = ({ label }) => (
  <div className="text-center text-gray-400 text-xs">{label}</div>
);

export default ArchCompare;
