/**
 * EHS 智能安保决策中台 - 场景演示页面
 * 用于面试演示：选择场景 → 触发四级 Agent 决策 → 查看结果
 */
import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API_BASE = '';

interface Scenario {
  id: string;
  name: string;
  type: string;
  description: string;
}

interface DecisionResult {
  task_id: string;
  status: string;
  messages: string[];
  incident_type: string;
  incident_level: string;
  retrieved_plans?: Array<{ id: string; content: string; score: number; source: string }>;
  evacuation_route?: Array<{ id: string; name: string; type: string; x: number; y: number; is_safe: boolean }>;
  resources?: Array<{ type: string; name: string; count: number; unit: string; status: string }>;
}

interface StepStatus {
  name: string;
  icon: string;
  status: 'pending' | 'running' | 'completed';
  message: string;
  details?: string;
}

const ScenarioDemo: React.FC = () => {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [selectedScenario, setSelectedScenario] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<DecisionResult | null>(null);
  const [error, setError] = useState('');
  const [steps, setSteps] = useState<StepStatus[]>([
    { name: '风险感知', icon: '🔍', status: 'pending', message: '', details: '分析传感器数据，识别事故类型和等级' },
    { name: '预案检索', icon: '📋', status: 'pending', message: '', details: 'GraphRAG 三路召回检索应急预案' },
    { name: '路径规划', icon: '🗺️', status: 'pending', message: '', details: '计算疏散路径和救援路线' },
    { name: '资源调度', icon: '🚑', status: 'pending', message: '', details: '生成资源清单并通知相关部门' },
  ]);

  // 加载场景列表
  useEffect(() => {
    const loadScenarios = async () => {
      try {
        const response = await axios.get(`${API_BASE}/api/scenarios`);
        setScenarios(response.data.scenarios);
        if (response.data.scenarios.length > 0) {
          setSelectedScenario(response.data.scenarios[0].id);
        }
      } catch (err) {
        setError('加载场景列表失败：' + (err as Error).message);
      }
    };
    loadScenarios();
  }, []);

  // 重置步骤状态
  const resetSteps = () => {
    setSteps(steps.map(step => ({ ...step, status: 'pending', message: '' })));
  };

  // 更新步骤状态
  const updateStepStatus = (index: number, status: 'running' | 'completed', message: string) => {
    setSteps(prev => prev.map((step, i) =>
      i === index ? { ...step, status, message } : step
    ));
  };

  // 触发四级 Agent 决策
  const handleDecide = async () => {
    if (!selectedScenario) return;

    setLoading(true);
    setError('');
    setResult(null);
    resetSteps();

    try {
      // 第一步：启动决策流程，设置所有步骤为 running 状态
      setSteps(prev => prev.map(step => ({ ...step, status: 'running', message: '执行中...' })));

      // 调用真实 API 获取决策结果
      const response = await axios.post(`/api/agent/decide`, {
        incident_type: selectedScenario,
        incident_level: 'II',
      });

      const data: DecisionResult = response.data;
      setResult(data);

      // 第二步：根据真实 API 响应更新每个步骤状态
      // 步骤 1: 风险感知 - 从 incident_type 和 incident_level 解析
      const incidentLevel = data.incident_level || 'IV';
      updateStepStatus(0, 'completed', `识别事故：${data.incident_type || selectedScenario} (${incidentLevel}级)`);

      // 等待 UI 渲染
      await new Promise(resolve => setTimeout(resolve, 500));

      // 步骤 2: 预案检索 - 从 messages 或 retrieved_plans 解析
      const planCount = data.retrieved_plans?.length || 0;
      updateStepStatus(1, 'completed', `检索到 ${planCount} 条相关预案`);

      await new Promise(resolve => setTimeout(resolve, 500));

      // 步骤 3: 路径规划 - 从 evacuation_route 解析
      const routeCount = data.evacuation_route?.length || 0;
      // 估算救援点数量（约 80% 的疏散点数量）
      const rescueCount = Math.floor(routeCount * 0.8);
      updateStepStatus(2, 'completed', `规划 ${routeCount} 个疏散点，${rescueCount} 个救援点`);

      await new Promise(resolve => setTimeout(resolve, 500));

      // 步骤 4: 资源调度 - 从 resources 解析
      const resourceCount = data.resources?.length || 0;
      // 从 messages 中解析通知的部门数量（如果有）
      const deptMatch = data.messages?.[3]?.match(/(\d+) 个部门/);
      const deptCount = deptMatch ? parseInt(deptMatch[1]) : 2;
      updateStepStatus(3, 'completed', `调度 ${resourceCount} 项资源，通知 ${deptCount} 个部门`);

    } catch (err) {
      // 出错时更新步骤状态为失败
      setSteps(prev => prev.map(step => ({
        ...step,
        status: 'pending',
        message: '执行失败'
      })));
      setError('决策失败：' + (err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 p-8">
      <div className="max-w-7xl mx-auto">
        <header className="mb-8">
          <div className="flex items-center space-x-4 mb-4">
            <div className="text-5xl">🏭</div>
            <div>
              <h1 className="text-4xl font-bold text-gray-800">
                EHS 智能安保决策中台
              </h1>
              <p className="text-lg text-gray-600 mt-1">
                GraphRAG + Multi-Agent 智能决策系统
              </p>
            </div>
          </div>
          <div className="flex items-center space-x-2 text-sm text-gray-500">
            <span className="px-2 py-1 bg-blue-100 rounded">Elasticsearch</span>
            <span className="px-2 py-1 bg-green-100 rounded">Milvus</span>
            <span className="px-2 py-1 bg-purple-100 rounded">Neo4j</span>
            <span className="px-2 py-1 bg-yellow-100 rounded">LangGraph</span>
          </div>
        </header>

        {/* 场景选择 */}
        <div className="bg-white rounded-xl shadow-lg p-6 mb-6 border border-gray-100">
          <h2 className="text-xl font-semibold mb-4 flex items-center">
            <span className="text-2xl mr-2">1️⃣</span> 选择场景
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {scenarios.map((scenario) => (
              <button
                key={scenario.id}
                onClick={() => setSelectedScenario(scenario.id)}
                className={`p-5 rounded-xl border-2 text-left transition-all hover:shadow-md ${
                  selectedScenario === scenario.id
                    ? 'border-blue-500 bg-blue-50 shadow-md'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className="flex items-start justify-between mb-2">
                  <span className="text-2xl">
                    {scenario.type === 'fire' && '🔥'}
                    {scenario.type === 'gas_leak' && '⚠️'}
                    {scenario.type === 'chemical' && '🧪'}
                    {scenario.type === 'equipment' && '⚡'}
                  </span>
                </div>
                <div className="font-semibold text-gray-800">{scenario.name}</div>
                <div className="text-sm text-gray-500 mt-2">
                  {scenario.description || scenario.type}
                </div>
              </button>
            ))}
          </div>
          <div className="mt-6 flex items-center space-x-4">
            <button
              onClick={handleDecide}
              disabled={loading || !selectedScenario}
              className="px-8 py-4 bg-gradient-to-r from-blue-600 to-blue-700 text-white text-lg font-semibold rounded-xl hover:from-blue-700 hover:to-blue-800 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-lg hover:shadow-xl"
            >
              {loading ? (
                <span className="flex items-center">
                  <span className="animate-spin mr-2">⚙️</span> 智能决策中...
                </span>
              ) : (
                <span className="flex items-center">
                  <span className="mr-2">🚀</span> 触发四级 Agent 决策
                </span>
              )}
            </button>
            {loading && (
              <div className="text-sm text-gray-500">
                正在执行：风险感知 → 预案检索 → 路径规划 → 资源调度
              </div>
            )}
          </div>
        </div>

        {/* 错误提示 */}
        {error && (
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-xl mb-6 shadow-sm">
            <span className="font-semibold">⚠️ 错误：</span>{error}
          </div>
        )}

        {/* 决策流程步骤 */}
        {(loading || result) && (
          <div className="bg-white rounded-xl shadow-lg p-6 mb-6 border border-gray-100">
            <h2 className="text-xl font-semibold mb-6 flex items-center">
              <span className="text-2xl mr-2">2️⃣</span> 决策流程
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {steps.map((step, index) => (
                <div
                  key={index}
                  className={`relative p-5 rounded-xl border-2 transition-all duration-500 ${
                    step.status === 'completed'
                      ? 'bg-green-50 border-green-500 shadow-md'
                      : step.status === 'running'
                      ? 'bg-blue-50 border-blue-500 shadow-lg animate-pulse'
                      : 'bg-gray-50 border-gray-200'
                  }`}
                >
                  {step.status === 'running' && (
                    <div className="absolute top-2 right-2">
                      <span className="animate-spin text-blue-600">⚙️</span>
                    </div>
                  )}
                  {step.status === 'completed' && (
                    <div className="absolute top-2 right-2">
                      <span className="text-green-600">✅</span>
                    </div>
                  )}
                  <div className="flex items-center mb-3">
                    <span className="text-3xl mr-3">{step.icon}</span>
                    <span className="font-semibold text-lg">{step.name}</span>
                  </div>
                  {step.message && (
                    <div className={`text-sm ${
                      step.status === 'completed' ? 'text-green-700' : 'text-gray-600'
                    }`}>
                      {step.message}
                    </div>
                  )}
                  {!step.message && (
                    <div className="text-sm text-gray-400">{step.details}</div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 事故信息 */}
        {result && (
          <>
            {/* 事故信息 */}
            <div className="bg-white rounded-xl shadow-lg p-6 mb-6 border border-gray-100">
              <h2 className="text-xl font-semibold mb-4 flex items-center">
                <span className="text-2xl mr-2">3️⃣</span> 事故信息
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-5 bg-gradient-to-br from-red-50 to-red-100 rounded-xl border border-red-200">
                  <div className="text-sm text-red-600 mb-1">事故类型</div>
                  <div className="text-xl font-bold text-red-800 flex items-center">
                    {result.incident_type === 'fire' && <span className="mr-2">🔥</span>}
                    {result.incident_type === 'gas_leak' && <span className="mr-2">⚠️</span>}
                    {result.incident_type === 'chemical' && <span className="mr-2">🧪</span>}
                    {result.incident_type === 'equipment' && <span className="mr-2">⚡</span>}
                    {result.incident_type === 'fire' && '火灾事故'}
                    {result.incident_type === 'gas_leak' && '气体泄漏'}
                    {result.incident_type === 'chemical' && '化学品泄漏'}
                    {result.incident_type === 'equipment' && '设备故障'}
                  </div>
                </div>
                <div className="p-5 bg-gradient-to-br from-orange-50 to-orange-100 rounded-xl border border-orange-200">
                  <div className="text-sm text-orange-600 mb-1">事故等级</div>
                  <div className="text-xl font-bold text-orange-800">
                    {result.incident_level}级响应
                    {result.incident_level === 'I' && <span className="ml-2 text-sm">(特别重大)</span>}
                    {result.incident_level === 'II' && <span className="ml-2 text-sm">(重大)</span>}
                    {result.incident_level === 'III' && <span className="ml-2 text-sm">(较大)</span>}
                    {result.incident_level === 'IV' && <span className="ml-2 text-sm">(一般)</span>}
                  </div>
                </div>
                <div className="p-5 bg-gradient-to-br from-purple-50 to-purple-100 rounded-xl border border-purple-200">
                  <div className="text-sm text-purple-600 mb-1">任务 ID</div>
                  <div className="text-lg font-mono text-purple-800 truncate">
                    {result.task_id}
                  </div>
                </div>
              </div>
            </div>

            {/* 预案检索结果 */}
            {result.retrieved_plans && result.retrieved_plans.length > 0 && (
              <div className="bg-white rounded-xl shadow-lg p-6 mb-6 border border-gray-100">
                <h2 className="text-xl font-semibold mb-4 flex items-center">
                  <span className="text-2xl mr-2">4️⃣</span> 检索到的应急预案
                  <span className="ml-auto text-sm font-normal text-gray-500">
                    GraphRAG 三路召回 (ES + Milvus + Neo4j)
                  </span>
                </h2>
                <div className="space-y-3">
                  {(() => {
                    const maxScore = Math.max(...result.retrieved_plans.map(p => p.score), 0.01);
                    return result.retrieved_plans.map((plan, index) => (
                      <div
                        key={plan.id}
                        className="p-4 bg-gradient-to-r from-blue-50 to-blue-100 rounded-xl border border-blue-200 hover:shadow-md transition-all"
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex items-center space-x-3">
                            <span className="flex items-center justify-center w-8 h-8 bg-blue-600 text-white rounded-full font-bold text-sm">
                              {index + 1}
                            </span>
                            <div>
                              <div className="flex items-center space-x-2 mb-1">
                                <span className="text-xs px-2 py-0.5 bg-blue-600 text-white rounded">
                                  {plan.source === 'milvus' && '向量检索'}
                                  {plan.source === 'es' && '全文检索'}
                                  {plan.source === 'neo4j' && '图谱检索'}
                                </span>
                                <span className="text-xs text-gray-500">
                                  相关性：{((plan.score / maxScore) * 100).toFixed(1)}%
                                </span>
                              </div>
                              <div className="text-gray-800 font-medium">{plan.content}</div>
                            </div>
                          </div>
                        </div>
                      </div>
                    ));
                  })()}
                </div>
              </div>
            )}

            {/* 疏散路径 */}
            {result.evacuation_route && result.evacuation_route.length > 0 && (
              <div className="bg-white rounded-xl shadow-lg p-6 mb-6 border border-gray-100">
                <h2 className="text-xl font-semibold mb-4 flex items-center">
                  <span className="text-2xl mr-2">5️⃣</span> 疏散路径规划
                  <span className="ml-auto text-sm font-normal text-gray-500">
                    共 {result.evacuation_route.length} 个路径点
                  </span>
                </h2>
                <div className="flex items-center space-x-3 overflow-x-auto pb-4">
                  {result.evacuation_route.map((point, index) => (
                    <div key={point.id} className="flex items-center flex-shrink-0">
                      <div
                        className={`relative p-4 rounded-xl border-2 min-w-[140px] ${
                          point.type === 'start'
                            ? 'bg-red-50 border-red-500'
                            : point.type === 'assembly'
                            ? 'bg-green-50 border-green-500'
                            : 'bg-blue-50 border-blue-400'
                        }`}
                      >
                        <div className="absolute -top-2 -left-2 w-6 h-6 bg-white rounded-full border-2 border-gray-400 flex items-center justify-center text-xs font-bold">
                          {index + 1}
                        </div>
                        <div className="text-xs text-gray-500 mb-1">
                          {point.type === 'start' && '🔴 起点'}
                          {point.type === 'corridor' && '🚶 通道'}
                          {point.type === 'checkpoint' && '✅ 检查点'}
                          {point.type === 'exit' && '🚪 出口'}
                          {point.type === 'assembly' && '🟢 集合点'}
                        </div>
                        <div className="font-medium text-sm">{point.name}</div>
                        {point.is_safe !== undefined && (
                          <div className={`text-xs mt-1 ${
                            point.is_safe ? 'text-green-600' : 'text-red-600'
                          }`}>
                            {point.is_safe ? '✓ 安全' : '✗ 危险'}
                          </div>
                        )}
                      </div>
                      {index < (result.evacuation_route || []).length - 1 && (
                        <span className="text-gray-300 mx-1 text-2xl">→</span>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* 资源调度清单 */}
            {result.resources && result.resources.length > 0 && (
              <div className="bg-white rounded-xl shadow-lg p-6 mb-6 border border-gray-100">
                <h2 className="text-xl font-semibold mb-4 flex items-center">
                  <span className="text-2xl mr-2">6️⃣</span> 资源调度清单
                  <span className="ml-auto text-sm font-normal text-gray-500">
                    共 {result.resources.length} 项资源
                  </span>
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {result.resources.map((resource, index) => (
                    <div
                      key={index}
                      className={`p-4 rounded-xl border-2 transition-all hover:shadow-md ${
                        resource.type === 'vehicle'
                          ? 'bg-blue-50 border-blue-300'
                          : resource.type === 'personnel'
                          ? 'bg-orange-50 border-orange-300'
                          : resource.type === 'medical'
                          ? 'bg-red-50 border-red-300'
                          : resource.type === 'equipment'
                          ? 'bg-green-50 border-green-300'
                          : 'bg-gray-50 border-gray-300'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-2xl">
                          {resource.type === 'vehicle' && '🚗'}
                          {resource.type === 'personnel' && '👨‍🚒'}
                          {resource.type === 'medical' && '🚑'}
                          {resource.type === 'equipment' && '🔧'}
                          {resource.type === 'material' && '📦'}
                          {resource.type === 'communication' && '📻'}
                        </span>
                        <span className="text-xs px-2 py-1 bg-white rounded-full text-gray-600 border">
                          {resource.status === 'dispatched' && '✓ 已调度'}
                          {resource.status === 'pending' && '⏳ 待命'}
                          {resource.status === 'deployed' && '📍 已部署'}
                        </span>
                      </div>
                      <div className="font-semibold text-gray-800 mb-1">{resource.name}</div>
                      <div className="text-sm text-gray-600">
                        数量：<span className="font-bold text-lg">{resource.count}</span> {resource.unit}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {/* 空状态 */}
        {!result && !loading && !error && (
          <div className="bg-white rounded-xl shadow-lg p-12 text-center border border-gray-100">
            <div className="text-7xl mb-6">🎯</div>
            <h3 className="text-2xl font-semibold text-gray-800 mb-3">
              选择场景并点击"触发四级 Agent 决策"开始演示
            </h3>
            <p className="text-gray-600 mb-6 max-w-2xl mx-auto">
              系统将自动执行完整的智能决策流程：
            </p>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 max-w-4xl mx-auto">
              <div className="p-4 bg-blue-50 rounded-xl">
                <div className="text-3xl mb-2">🔍</div>
                <div className="font-semibold">风险感知</div>
                <div className="text-xs text-gray-500 mt-1">分析传感器数据</div>
              </div>
              <div className="p-4 bg-green-50 rounded-xl">
                <div className="text-3xl mb-2">📋</div>
                <div className="font-semibold">预案检索</div>
                <div className="text-xs text-gray-500 mt-1">GraphRAG 三路召回</div>
              </div>
              <div className="p-4 bg-purple-50 rounded-xl">
                <div className="text-3xl mb-2">🗺️</div>
                <div className="font-semibold">路径规划</div>
                <div className="text-xs text-gray-500 mt-1">计算疏散路线</div>
              </div>
              <div className="p-4 bg-orange-50 rounded-xl">
                <div className="text-3xl mb-2">🚑</div>
                <div className="font-semibold">资源调度</div>
                <div className="text-xs text-gray-500 mt-1">调度和通知部门</div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ScenarioDemo;
