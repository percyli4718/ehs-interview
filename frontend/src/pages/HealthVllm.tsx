import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';

// ── API types ──────────────────────────────────────────────────────────────

interface ModelInfo {
  name: string;
  parameters: string;
  quantization: string;
}

interface ModelConfig {
  max_tokens: number;
  temperature: number;
  top_p: number;
  gpu_memory_utilization: number;
  max_model_len: number;
}

interface Metrics {
  avg_latency_ms: number | null;
  tokens_per_second: number | null;
  requests_per_minute: number | null;
  queue_length: number | null;
}

interface VllmDetailResponse {
  health: { status: 'healthy' | 'unhealthy' };
  error?: string;
  model?: ModelInfo;
  config?: ModelConfig;
  metrics?: Metrics;
}

// ── Helpers ────────────────────────────────────────────────────────────────

const formatNumber = (n: number | null): string => {
  if (n == null) return 'N/A';
  if (n >= 1000) return n.toLocaleString('zh-CN', { maximumFractionDigits: 0 });
  if (n >= 100) return n.toFixed(1);
  return n.toFixed(2);
};

// ── Page ───────────────────────────────────────────────────────────────────

const HealthVllm: React.FC = () => {
  const [data, setData] = useState<VllmDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchData = useCallback(async () => {
    try {
      const res = await axios.get('/api/infra/vllm-detail');
      setData(res.data);
    } catch (err) {
      setError('加载 vLLM 数据失败：' + (err as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // ── Loading state ────────────────────────────────────────────────────

  if (loading) return (
    <div className="flex items-center justify-center py-20">
      <div className="text-center">
        <div className="animate-spin rounded-full h-10 w-10 border-4 border-blue-500 border-t-transparent mx-auto mb-3" />
        <p className="text-gray-500 text-sm">正在加载 vLLM 推理服务数据...</p>
      </div>
    </div>
  );

  const isHealthy = data?.health?.status === 'healthy';

  return (
    <div className="max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">vLLM 推理服务</h1>
          <p className="text-gray-500 text-sm mt-1">推理引擎状态 · 模型配置 · 性能指标</p>
        </div>
        <span
          className={`px-4 py-2 rounded-full text-white text-sm font-medium ${
            isHealthy ? 'bg-green-500' : 'bg-red-500'
          }`}
        >
          {isHealthy ? '健康' : '不可用'}
        </span>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg mb-6 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={fetchData} className="text-sm underline ml-4">重试</button>
        </div>
      )}

      {/* Model Info Card — always shown if model data exists */}
      {data?.model && (
        <div className="bg-white rounded-xl shadow border border-gray-200 p-6 mb-6">
          <h3 className="text-sm font-medium text-gray-500 mb-4">模型信息</h3>
          <div className="grid grid-cols-3 gap-4">
            <InfoItem label="模型名称" value={data.model.name} />
            <InfoItem label="参数量" value={data.model.parameters} />
            <InfoItem label="量化方式" value={data.model.quantization} />
          </div>
        </div>
      )}

      {/* Unhealthy banner */}
      {!isHealthy && (
        <div className="bg-yellow-50 border border-yellow-300 rounded-xl p-6 mb-6">
          <div className="flex items-start gap-3">
            <span className="text-2xl mt-0.5">⚠️</span>
            <div>
              <h4 className="font-medium text-yellow-800">vLLM 服务未启动</h4>
              <p className="text-sm text-yellow-700 mt-1">
                本地演示环境使用 OpenAI SDK 兼容接口替代。vLLM 推理引擎仅在完整部署环境中运行。
              </p>
              {data?.error && (
                <p className="text-xs text-yellow-600 mt-2 font-mono">{data.error}</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Metrics Cards — only when healthy */}
      {isHealthy && data?.metrics && (
        <>
          <div className="grid grid-cols-4 gap-4 mb-6">
            <MetricCard
              label="平均延迟"
              value={`${formatNumber(data.metrics.avg_latency_ms)} ms`}
              icon="⏱️"
              color="blue"
            />
            <MetricCard
              label="Tokens/秒"
              value={formatNumber(data.metrics.tokens_per_second)}
              icon="⚡"
              color="green"
            />
            <MetricCard
              label="请求数/分钟"
              value={formatNumber(data.metrics.requests_per_minute)}
              icon="📊"
              color="purple"
            />
            <MetricCard
              label="队列长度"
              value={data.metrics.queue_length != null ? data.metrics.queue_length.toString() : 'N/A'}
              icon="📋"
              color={(data.metrics.queue_length ?? 0) > 10 ? 'red' : 'amber'}
            />
          </div>

          {/* Config Table */}
          {data.config && (
            <div className="bg-white rounded-xl shadow border border-gray-200 p-6">
              <h3 className="text-sm font-medium text-gray-500 mb-4">推理配置</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-200 text-left text-gray-500">
                      <th className="pb-3 font-medium w-1/3">参数</th>
                      <th className="pb-3 font-medium">值</th>
                    </tr>
                  </thead>
                  <tbody>
                    <ConfigRow label="max_tokens" value={data.config.max_tokens} />
                    <ConfigRow label="temperature" value={data.config.temperature} />
                    <ConfigRow label="top_p" value={data.config.top_p} />
                    <ConfigRow label="gpu_memory_utilization" value={data.config.gpu_memory_utilization} />
                    <ConfigRow label="max_model_len" value={data.config.max_model_len} />
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};

// ── Sub-components ─────────────────────────────────────────────────────────

const InfoItem: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div className="bg-gray-50 rounded-lg p-3">
    <span className="text-xs text-gray-500">{label}</span>
    <p className="text-sm font-medium text-gray-800 mt-1 font-mono">{value}</p>
  </div>
);

const colorMap: Record<string, { bg: string; text: string }> = {
  blue: { bg: 'bg-blue-50', text: 'text-blue-600' },
  green: { bg: 'bg-green-50', text: 'text-green-600' },
  purple: { bg: 'bg-purple-50', text: 'text-purple-600' },
  amber: { bg: 'bg-amber-50', text: 'text-amber-600' },
  red: { bg: 'bg-red-50', text: 'text-red-600' },
};

const MetricCard: React.FC<{
  label: string;
  value: string;
  icon: string;
  color: string;
}> = ({ label, value, icon, color }) => {
  const colors = colorMap[color] || colorMap.blue;
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-gray-500">{label}</span>
        <span className={`text-lg ${colors.text}`}>{icon}</span>
      </div>
      <div className={`text-2xl font-bold ${colors.text}`}>{value}</div>
    </div>
  );
};

const ConfigRow: React.FC<{ label: string; value: number }> = ({ label, value }) => (
  <tr className="border-b border-gray-100 hover:bg-gray-50">
    <td className="py-3 font-mono text-xs text-gray-700">{label}</td>
    <td className="py-3 font-mono text-xs text-gray-600">{value}</td>
  </tr>
);

export default HealthVllm;
