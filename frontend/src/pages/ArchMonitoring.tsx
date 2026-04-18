import React, { useState } from 'react';
import { LineChart, Line, BarChart, Bar, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import ArchLayout from '../components/ArchLayout';
import { useMock } from '../mocks/useMock';
import { javaMetrics, aiMetrics, vectorDbMetrics, istioTrafficMetrics, ragasMetrics, alerts, alertRules } from '../mocks/monitoring';

type TimeRange = '1h' | '6h' | '24h' | '7d';

const ArchMonitoring: React.FC = () => {
  const [timeRange, setTimeRange] = useState<TimeRange>('1h');
  const java = javaMetrics;
  const ai = aiMetrics;
  const vdb = vectorDbMetrics;
  const istio = istioTrafficMetrics;
  const ragas = ragasMetrics;
  const { data: alertList } = useMock(alerts);
  const { data: rules } = useMock(alertRules);

  const lastN = timeRange === '1h' ? 60 : timeRange === '6h' ? 36 : timeRange === '24h' ? 24 : 7;
  const slice = <T,>(arr: T[]) => arr.slice(-lastN);

  return (
    <ArchLayout>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">监控告警仪表盘</h1>
          <p className="text-gray-500 text-sm mt-1">Prometheus + Grafana · 服务指标采集 + 告警</p>
        </div>
        <div className="flex gap-1 bg-gray-100 rounded-lg p-1">
          {(['1h', '6h', '24h', '7d'] as TimeRange[]).map(r => (
            <button
              key={r}
              onClick={() => setTimeRange(r)}
              className={`px-3 py-1 rounded-md text-xs font-medium ${timeRange === r ? 'bg-white shadow text-gray-900' : 'text-gray-500'}`}
            >
              {r}
            </button>
          ))}
        </div>
      </div>

      {/* Chart Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
        <ChartCard title="服务 QPS">
          <ResponsiveContainer width="100%" height={160}>
            <AreaChart data={slice(java.qps)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="time" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Area type="monotone" dataKey="value" stroke="#3b82f6" fill="#3b82f620" name="QPS" />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Java P99 延迟 (ms)">
          <ResponsiveContainer width="100%" height={160}>
            <LineChart data={slice(java.httpLatencyP99)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="time" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Line type="monotone" dataKey="value" stroke="#ef4444" strokeWidth={2} dot={false} name="P99" />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="AI RAG 延迟 (ms)">
          <ResponsiveContainer width="100%" height={160}>
            <LineChart data={slice(ai.ragLatency)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="time" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Line type="monotone" dataKey="value" stroke="#f59e0b" strokeWidth={2} dot={false} name="RAG延迟" />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="向量库 QPS">
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={slice(vdb.milvusQps)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="time" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="value" fill="#8b5cf6" name="Milvus QPS" radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Istio 成功率 (%)">
          <ResponsiveContainer width="100%" height={160}>
            <AreaChart data={slice(istio.successRate)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="time" tick={{ fontSize: 10 }} />
              <YAxis domain={[95, 100]} tick={{ fontSize: 10 }} />
              <Tooltip />
              <Area type="monotone" dataKey="value" stroke="#22c55e" fill="#22c55e20" name="成功率" />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Ragas 评分">
          <ResponsiveContainer width="100%" height={160}>
            <LineChart data={[
              { name: 'Faithfulness', value: ragas.faithfulness.slice(-1)[0]?.value || 0 },
              { name: 'Recall', value: ragas.contextRecall.slice(-1)[0]?.value || 0 },
              { name: 'Precision', value: ragas.contextPrecision.slice(-1)[0]?.value || 0 },
              { name: 'Relevance', value: ragas.answerRelevance.slice(-1)[0]?.value || 0 },
            ]}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="name" tick={{ fontSize: 10 }} />
              <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="value" fill="#06b6d4" name="评分" radius={[4, 4, 0, 0]} />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Alerts + Rules */}
      <div className="grid grid-cols-2 gap-4">
        {/* Alert Timeline */}
        <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-200 font-semibold text-sm text-gray-700">告警时间线</div>
          <div className="divide-y divide-gray-100 max-h-64 overflow-auto">
            {alertList.map(alert => (
              <div key={alert.id} className="px-4 py-3 flex items-start gap-3">
                <div className={`w-2.5 h-2.5 rounded-full mt-1.5 shrink-0 ${
                  alert.severity === 'critical' ? 'bg-red-500' : alert.severity === 'warning' ? 'bg-amber-500' : 'bg-blue-500'
                }`} />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-sm">{alert.name}</span>
                    <span className={`text-xs px-1.5 py-0.5 rounded ${
                      alert.status === 'firing' ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'
                    }`}>{alert.status === 'firing' ? '🔥 Firing' : '✅ Resolved'}</span>
                  </div>
                  <p className="text-xs text-gray-500 mt-0.5">{alert.description}</p>
                  <span className="text-xs text-gray-400">{alert.timestamp}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Alert Rules */}
        <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-200 font-semibold text-sm text-gray-700">告警规则</div>
          <div className="divide-y divide-gray-100">
            {rules.map(rule => (
              <div key={rule.name} className="px-4 py-3">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-sm font-mono">{rule.name}</span>
                  <span className={`text-xs px-2 py-0.5 rounded ${
                    rule.severity === 'critical' ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-700'
                  }`}>{rule.severity}</span>
                </div>
                <code className="text-xs text-gray-500 block mt-1 break-all">{rule.condition}</code>
                <div className="flex gap-3 text-xs text-gray-400 mt-1">
                  <span>阈值: {rule.threshold}</span>
                  <span>持续时间: {rule.duration}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </ArchLayout>
  );
};

const ChartCard: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => (
  <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
    <div className="px-4 py-2.5 border-b border-gray-100 text-sm font-medium text-gray-700">{title}</div>
    <div className="p-3">{children}</div>
  </div>
);

export default ArchMonitoring;
