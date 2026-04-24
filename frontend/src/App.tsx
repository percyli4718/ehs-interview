import React from 'react';
import { BrowserRouter, Routes, Route, Link, Navigate, useLocation } from 'react-router-dom';
import RAGSearch from './pages/RAGSearch';
import Health from './pages/Health';
import ScenarioDemo from './pages/ScenarioDemo';
import ArchCompare from './pages/ArchCompare';
import ArchCoverage from './pages/ArchCoverage';
import ArchK8s from './pages/ArchK8s';
import ArchIstio from './pages/ArchIstio';
import ArchMonitoring from './pages/ArchMonitoring';
import ArchLlmops from './pages/ArchLlmops';
import ArchEvals from './pages/ArchEvals';
import ArchPrompts from './pages/ArchPrompts';
import ArchMlflow from './pages/ArchMlflow';
import MLOpsRegistry from './pages/MLOpsRegistry';
import ArchPromptEvolution from './pages/ArchPromptEvolution';
import LLMOpsCost from './pages/LLMOpsCost';
import DevSecOpsPipeline from './pages/DevSecOpsPipeline';
import HealthVllm from './pages/HealthVllm';

const ArchRoutes: React.FC = () => {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/arch/compare" replace />} />
      <Route path="compare" element={<ArchCompare />} />
      <Route path="coverage" element={<ArchCoverage />} />
      <Route path="k8s" element={<ArchK8s />} />
      <Route path="istio" element={<ArchIstio />} />
      <Route path="monitoring" element={<ArchMonitoring />} />
      <Route path="llmops" element={<ArchLlmops />} />
      <Route path="evals" element={<ArchEvals />} />
      <Route path="mlflow" element={<ArchMlflow />} />
      <Route path="mlops/registry" element={<MLOpsRegistry />} />
      <Route path="prompts" element={<ArchPrompts />} />
      <Route path="prompt-evolution" element={<ArchPromptEvolution />} />
      <Route path="llmops/cost" element={<LLMOpsCost />} />
      <Route path="devsecops" element={<DevSecOpsPipeline />} />
      <Route path="*" element={<Navigate to="/arch/compare" replace />} />
    </Routes>
  );
};

const NavBar: React.FC = () => {
  const location = useLocation();
  const [archOpen, setArchOpen] = React.useState(false);

  const archItems = [
    { path: '/arch/compare', label: '架构对比' },
    { path: '/arch/coverage', label: '覆盖分析' },
    { path: '/arch/k8s', label: 'K8s 部署' },
    { path: '/arch/istio', label: 'Istio 网格' },
    { path: '/arch/monitoring', label: '监控告警' },
    { path: '/arch/llmops', label: 'LLMOps' },
    { path: '/arch/llmops/cost', label: 'LLMOps 成本与 ROI' },
    { path: '/arch/evals', label: 'RAG 评估' },
    { path: '/arch/mlflow', label: 'MLflow 实验' },
    { path: '/arch/mlops/registry', label: 'MLOps 模型注册表' },
    { path: '/arch/prompts', label: 'Prompt 管理' },
    { path: '/arch/prompt-evolution', label: 'Prompt 自进化' },
    { path: '/arch/devsecops', label: 'DevSecOps' },
  ];

  const isArchActive = location.pathname.startsWith('/arch');

  return (
    <nav className="bg-blue-600 text-white p-4">
      <div className="container mx-auto flex justify-between items-center">
        <h1 className="text-xl font-bold">EHS 智能安保决策中台</h1>
        <div className="space-x-4 flex items-center gap-4">
          <Link to="/" className={`hover:underline ${location.pathname === '/' ? 'font-bold underline' : ''}`}>RAG 检索</Link>
          <Link to="/demo" className={`hover:underline ${location.pathname === '/demo' ? 'font-bold underline' : ''}`}>场景演示</Link>
          <Link to="/health" className={`hover:underline ${location.pathname === '/health' ? 'font-bold underline' : ''}`}>健康检查</Link>
          <Link to="/vllm" className={`hover:underline ${location.pathname === '/vllm' ? 'font-bold underline' : ''}`}>vLLM</Link>

          {/* Architecture Dropdown */}
          <div className="relative">
            <button
              onClick={() => setArchOpen(!archOpen)}
              className={`hover:underline flex items-center gap-1 ${isArchActive ? 'font-bold underline' : ''}`}
            >
              架构演示
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={archOpen ? 'M5 15l7-7 7 7' : 'M19 9l-7 7-7-7'} />
              </svg>
            </button>
            {archOpen && (
              <div className="absolute right-0 top-full mt-1 bg-white text-gray-800 rounded-lg shadow-lg py-2 min-w-[140px] z-50">
                {archItems.map(item => (
                  <Link
                    key={item.path}
                    to={item.path}
                    onClick={() => setArchOpen(false)}
                    className={`block px-4 py-2 text-sm hover:bg-blue-50 ${
                      location.pathname === item.path ? 'bg-blue-100 text-blue-700 font-medium' : ''
                    }`}
                  >
                    {item.label}
                  </Link>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
};

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-100">
        <NavBar />

        <main className="container mx-auto p-4">
          <Routes>
            <Route path="/" element={<RAGSearch />} />
            <Route path="/demo" element={<ScenarioDemo />} />
            <Route path="/health" element={<Health />} />
            <Route path="/vllm" element={<HealthVllm />} />
            <Route path="/arch/*" element={<ArchRoutes />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
};

export default App;
