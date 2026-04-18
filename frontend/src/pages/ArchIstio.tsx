import React, { useMemo, useState } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import ArchLayout from '../components/ArchLayout';
import { useMock } from '../mocks/useMock';
import { istioNodes, istioEdges, routeRules, RouteRule } from '../mocks/istio';

const ArchIstio: React.FC = () => {
  const { data: nodes } = useMock(istioNodes);
  const { data: edges } = useMock(istioEdges);
  const { data: routes } = useMock(routeRules);
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<number | null>(null);
  const [containerRef, setContainerRef] = useState<HTMLDivElement | null>(null);
  const [dimensions, setDimensions] = useState({ width: 600, height: 384 });

  React.useEffect(() => {
    if (!containerRef) return;
    const observer = new ResizeObserver(entries => {
      for (const entry of entries) {
        setDimensions({ width: entry.contentRect.width, height: entry.contentRect.height });
      }
    });
    observer.observe(containerRef);
    return () => observer.disconnect();
  }, [containerRef]);

  const graphData = useMemo(() => ({
    nodes: nodes.map(n => ({
      id: n.id,
      name: n.label,
      type: n.type,
      port: n.port,
      protocol: n.protocol,
      mtls: n.mtls,
      circuitBreaker: n.circuitBreaker,
      sidecar: n.sidecar,
    })),
    links: edges.map((e, i) => ({
      source: e.source,
      target: e.target,
      mtls: e.mtls,
      traffic: e.traffic,
      _index: i,
    })),
  }), [nodes, edges]);

  const nodeColor = (type: string) => {
    const colors: Record<string, string> = {
      gateway: '#3b82f6', backend: '#f97316', ai: '#22c55e',
      frontend: '#f59e0b', database: '#8b5cf6', cache: '#ef4444', vector: '#06b6d4',
    };
    return colors[type] || '#6b7280';
  };

  const selectedNodeData = selectedNode ? nodes.find(n => n.id === selectedNode) : null;
  const selectedEdgeData = selectedEdge !== null ? edges[selectedEdge] : null;

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">Istio 网格拓扑</h1>
        <p className="text-gray-500 text-sm mt-1">Service Mesh · mTLS · 熔断 · 流量路由</p>
      </div>

      <div className="flex gap-6">
        {/* Topology Graph */}
        <div className="flex-1 bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">服务拓扑</span>
            <div className="flex gap-3 text-xs text-gray-500">
              <span className="flex items-center gap-1">
                <span className="w-3 h-0.5 bg-blue-500 inline-block" /> mTLS 加密
              </span>
              <span className="flex items-center gap-1">
                <span className="w-3 h-0.5 bg-gray-300 inline-block" /> 明文通信
              </span>
              <span className="flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-green-500 inline-block" /> 健康
              </span>
              <span className="flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-red-500 inline-block" /> 熔断
              </span>
            </div>
          </div>
          <div className="h-96" ref={setContainerRef}>
            <ForceGraph2D
              width={dimensions.width}
              height={dimensions.height}
              graphData={graphData}
              nodeLabel="name"
              nodeColor={d => nodeColor((d as any).type)}
              nodeRelSize={6}
              linkWidth={d => (d as any).traffic === 'high' ? 3 : (d as any).traffic === 'medium' ? 2 : 1}
              linkColor={d => (d as any).mtls ? '#3b82f6' : '#d1d5db'}
              linkDirectionalParticles={d => (d as any).traffic === 'high' ? 2 : 1}
              linkDirectionalParticleSpeed={0.003}
              linkDirectionalParticleColor={() => '#60a5fa'}
              onNodeClick={node => {
                const id = (node as any).id;
                setSelectedNode(id === selectedNode ? null : id);
              }}
              onLinkClick={link => {
                const idx = edges.findIndex(e => e.source === (link as any).source.id && e.target === (link as any).target.id);
                setSelectedEdge(idx === selectedEdge ? null : idx);
              }}
              backgroundColor="#ffffff"
            />
          </div>
        </div>

        {/* Detail Panel */}
        <div className="w-72 shrink-0 space-y-4">
          {selectedNodeData ? (
            <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
              <h3 className="font-bold text-gray-800 mb-3 flex items-center gap-2">
                <span className="w-3 h-3 rounded-full" style={{ backgroundColor: nodeColor(selectedNodeData.type) }} />
                {selectedNodeData.label}
              </h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between"><span className="text-gray-500">端口</span><span className="font-mono">{selectedNodeData.port}</span></div>
                <div className="flex justify-between"><span className="text-gray-500">协议</span><span>{selectedNodeData.protocol}</span></div>
                <div className="flex justify-between"><span className="text-gray-500">mTLS</span>
                  <span className={selectedNodeData.mtls ? 'text-green-600' : 'text-gray-400'}>
                    {selectedNodeData.mtls ? '🔒 已加密' : '未加密'}
                  </span>
                </div>
                <div className="flex justify-between"><span className="text-gray-500">Sidecar</span>
                  <span>{selectedNodeData.sidecar ? '✅ 已注入' : '—'}</span>
                </div>
                <div className="flex justify-between"><span className="text-gray-500">熔断器</span>
                  <CircuitBreakerBadge status={selectedNodeData.circuitBreaker} />
                </div>
              </div>
            </div>
          ) : selectedEdgeData ? (
            <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
              <h3 className="font-bold text-gray-800 mb-3">流量详情</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between"><span className="text-gray-500">来源</span><span className="font-medium">{selectedEdgeData.source}</span></div>
                <div className="flex justify-between"><span className="text-gray-500">目标</span><span className="font-medium">{selectedEdgeData.target}</span></div>
                <div className="flex justify-between"><span className="text-gray-500">mTLS</span>
                  <span className={selectedEdgeData.mtls ? 'text-green-600' : 'text-gray-400'}>
                    {selectedEdgeData.mtls ? '🔒 已加密' : '未加密'}
                  </span>
                </div>
                <div className="flex justify-between"><span className="text-gray-500">流量</span>
                  <span className={`px-2 py-0.5 rounded text-xs ${
                    selectedEdgeData.traffic === 'high' ? 'bg-red-100 text-red-700' :
                    selectedEdgeData.traffic === 'medium' ? 'bg-amber-100 text-amber-700' : 'bg-green-100 text-green-700'
                  }`}>{selectedEdgeData.traffic}</span>
                </div>
              </div>
            </div>
          ) : (
            <div className="bg-gray-50 rounded-xl border border-gray-200 p-6 text-center text-sm text-gray-400">
              点击节点或连线查看详情
            </div>
          )}

          {/* Route Rules */}
          <div className="bg-white rounded-xl shadow border border-gray-200 p-4">
            <h3 className="font-bold text-gray-800 mb-3">VirtualService 路由</h3>
            <div className="space-y-2">
              {routes.map((rule: RouteRule, i: number) => (
                <div key={i} className="bg-gray-50 rounded-lg p-3 text-xs">
                  <div className="flex items-center gap-2 mb-1">
                    <code className="bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded">{rule.match}</code>
                    <span className="text-gray-400">→</span>
                    <span className="font-medium">{rule.destination}:{rule.port}</span>
                  </div>
                  <div className="flex gap-3 text-gray-500">
                    {rule.timeout && <span>超时: {rule.timeout}</span>}
                    {rule.retries && <span>重试: {rule.retries}次</span>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </ArchLayout>
  );
};

const CircuitBreakerBadge: React.FC<{ status: string }> = ({ status }) => {
  const config: Record<string, { bg: string; text: string; label: string }> = {
    healthy: { bg: 'bg-green-100', text: 'text-green-700', label: '✅ 健康' },
    'half-open': { bg: 'bg-amber-100', text: 'text-amber-700', label: '⚠️ 半开' },
    open: { bg: 'bg-red-100', text: 'text-red-700', label: '🔴 熔断' },
  };
  const c = config[status] || config.healthy;
  return <span className={`${c.bg} ${c.text} px-2 py-0.5 rounded text-xs font-medium`}>{c.label}</span>;
};

export default ArchIstio;
