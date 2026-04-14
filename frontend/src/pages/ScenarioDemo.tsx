/**
 * EHS 智能安保决策中台 - 场景演示页面
 * 用于面试演示：选择场景 → 触发四级 Agent 决策 → 查看结果
 */
import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API_BASE = 'http://localhost:8000';

interface Scenario {
  id: string;
  name: string;
  type: string;
}

interface SensorData {
  temperature: number;
  smoke: number;
  gas: number;
  humidity: number;
  pressure: number;
  timestamp: string;
}

interface DecisionResult {
  task_id: string;
  status: string;
  messages: string[];
  incident_type: string;
  incident_level: string;
  retrieved_plans?: Array<{ id: string; content: string; score: number; source: string }>;
  evacuation_route?: Array<{ id: string; name: string; type: string }>;
  resources?: Array<{ type: string; name: string; count: number }>;
}

const ScenarioDemo: React.FC = () => {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [selectedScenario, setSelectedScenario] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<DecisionResult | null>(null);
  const [error, setError] = useState('');
  const [activeStep, setActiveStep] = useState(0);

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

  // 触发四级 Agent 决策
  const handleDecide = async () => {
    if (!selectedScenario) return;

    setLoading(true);
    setError('');
    setResult(null);
    setActiveStep(0);

    try {
      const response = await axios.post(`${API_BASE}/api/agent/decide`, {
        scenario_id: selectedScenario,
      });

      setResult(response.data);

      // 模拟步骤动画
      const steps = response.data.messages.length;
      for (let i = 0; i < steps; i++) {
        await new Promise(resolve => setTimeout(resolve, 500));
        setActiveStep(i + 1);
      }
    } catch (err) {
      setError('决策失败：' + (err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const getStepIcon = (index: number) => {
    const icons = ['🔍', '📋', '🗺️', '🚑'];
    return icons[index] || '✅';
  };

  const getStepName = (index: number) => {
    const names = ['风险感知', '预案检索', '路径规划', '资源调度'];
    return names[index] || '完成';
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-6xl mx-auto">
        <header className="mb-8">
          <h1 className="text-3xl font-bold text-gray-800 mb-2">
            EHS 智能安保决策中台 - 场景演示
          </h1>
          <p className="text-gray-600">
            选择预设场景 → 触发四级 Agent 决策 → 查看处置方案
          </p>
        </header>

        {/* 场景选择 */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4">1. 选择场景</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {scenarios.map((scenario) => (
              <button
                key={scenario.id}
                onClick={() => setSelectedScenario(scenario.id)}
                className={`p-4 rounded-lg border-2 text-left transition-all ${
                  selectedScenario === scenario.id
                    ? 'border-blue-500 bg-blue-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className="font-medium">{scenario.name}</div>
                <div className="text-sm text-gray-500 mt-1">
                  类型：{scenario.type}
                </div>
              </button>
            ))}
          </div>
          <button
            onClick={handleDecide}
            disabled={loading || !selectedScenario}
            className="mt-6 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? '决策中...' : '触发四级 Agent 决策'}
          </button>
        </div>

        {/* 错误提示 */}
        {error && (
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-6">
            {error}
          </div>
        )}

        {/* 决策结果 */}
        {result && (
          <>
            {/* 步骤进度 */}
            <div className="bg-white rounded-lg shadow p-6 mb-6">
              <h2 className="text-xl font-semibold mb-4">2. 决策流程</h2>
              <div className="flex items-center space-x-4">
                {result.messages.map((message, index) => (
                  <div
                    key={index}
                    className={`flex items-center px-4 py-2 rounded-lg transition-all ${
                      index + 1 <= activeStep
                        ? 'bg-green-100 text-green-800'
                        : 'bg-gray-100 text-gray-400'
                    }`}
                  >
                    <span className="text-2xl mr-2">{getStepIcon(index)}</span>
                    <div>
                      <div className="font-medium">{getStepName(index)}</div>
                      <div className="text-sm">{message}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* 事故信息 */}
            <div className="bg-white rounded-lg shadow p-6 mb-6">
              <h2 className="text-xl font-semibold mb-4">3. 事故信息</h2>
              <div className="grid grid-cols-2 gap-4">
                <div className="p-4 bg-red-50 rounded-lg">
                  <div className="text-sm text-gray-500">事故类型</div>
                  <div className="text-lg font-medium text-red-700">
                    {result.incident_type === 'fire' && '🔥 火灾'}
                    {result.incident_type === 'gas_leak' && '⚠️ 气体泄漏'}
                    {result.incident_type === 'chemical' && '🧪 化学品泄漏'}
                    {result.incident_type === 'equipment' && '⚡ 设备故障'}
                  </div>
                </div>
                <div className="p-4 bg-orange-50 rounded-lg">
                  <div className="text-sm text-gray-500">事故等级</div>
                  <div className="text-lg font-medium text-orange-700">
                    {result.incident_level}级响应
                    {result.incident_level === 'I' && ' 特别重大'}
                    {result.incident_level === 'II' && ' 重大'}
                    {result.incident_level === 'III' && ' 较大'}
                    {result.incident_level === 'IV' && ' 一般'}
                  </div>
                </div>
              </div>
            </div>

            {/* 预案检索结果 */}
            {result.retrieved_plans && result.retrieved_plans.length > 0 && (
              <div className="bg-white rounded-lg shadow p-6 mb-6">
                <h2 className="text-xl font-semibold mb-4">4. 检索到的应急预案</h2>
                <div className="space-y-2">
                  {result.retrieved_plans.map((plan, index) => (
                    <div key={plan.id} className="p-3 bg-blue-50 rounded-lg">
                      <span className="text-blue-700 font-medium">
                        {index + 1}. {plan.content}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* 疏散路径 */}
            {result.evacuation_route && result.evacuation_route.length > 0 && (
              <div className="bg-white rounded-lg shadow p-6 mb-6">
                <h2 className="text-xl font-semibold mb-4">5. 疏散路径</h2>
                <div className="flex items-center space-x-2 overflow-x-auto">
                  {result.evacuation_route.map((point, index) => (
                    <div key={point.id} className="flex items-center">
                      <div className="p-3 bg-green-50 rounded-lg min-w-[120px]">
                        <div className="text-sm text-gray-500">{point.type}</div>
                        <div className="font-medium">{point.name}</div>
                      </div>
                      {index < result.evacuation_route.length - 1 && (
                        <span className="text-gray-400 mx-2">→</span>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* 资源调度清单 */}
            {result.resources && result.resources.length > 0 && (
              <div className="bg-white rounded-lg shadow p-6 mb-6">
                <h2 className="text-xl font-semibold mb-4">6. 资源调度清单</h2>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {result.resources.map((resource, index) => (
                    <div key={index} className="p-4 border rounded-lg">
                      <div className="text-sm text-gray-500">
                        {resource.type === 'vehicle' && '🚗 车辆'}
                        {resource.type === 'personnel' && '👨‍🚒 人员'}
                        {resource.type === 'medical' && '🚑 医疗'}
                        {resource.type === 'equipment' && '🔧 设备'}
                      </div>
                      <div className="font-medium mt-1">
                        {resource.name} × {resource.count}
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
          <div className="bg-white rounded-lg shadow p-12 text-center">
            <div className="text-6xl mb-4">🎯</div>
            <h3 className="text-xl font-medium text-gray-700 mb-2">
              点击"触发四级 Agent 决策"开始演示
            </h3>
            <p className="text-gray-500">
              系统将自动执行：风险感知 → 预案检索 → 路径规划 → 资源调度
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default ScenarioDemo;
