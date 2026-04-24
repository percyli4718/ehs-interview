import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

const navItems = [
  { path: '/arch/compare', label: '架构对比', icon: '🏗️' },
  { path: '/arch/coverage', label: '覆盖分析', icon: '📊' },
  { path: '/arch/k8s', label: 'K8s 部署', icon: '🐳' },
  { path: '/arch/istio', label: 'Istio 网格', icon: '🌐' },
  { path: '/arch/monitoring', label: '监控告警', icon: '📈' },
  { path: '/arch/llmops', label: 'LLMOps', icon: '🤖' },
  { path: '/arch/evals', label: 'RAG 评估', icon: '🔍' },
  { path: '/arch/mlflow', label: 'MLflow 实验', icon: '🧪' },
  { path: '/arch/mlops/registry', label: 'MLOps 模型注册表', icon: '📋' },
  { path: '/arch/prompt-evolution', label: 'Prompt 自进化', icon: '🧬' },
  { path: '/arch/llmops/cost', label: '成本与 ROI', icon: '💰' },
];

interface ArchLayoutProps {
  children: React.ReactNode;
}

const ArchLayout: React.FC<ArchLayoutProps> = ({ children }) => {
  const location = useLocation();
  const navigate = useNavigate();

  return (
    <div className="flex min-h-[calc(100vh-64px)]">
      {/* Sidebar */}
      <aside className="w-56 bg-white border-r border-gray-200 p-4 shrink-0">
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-4">架构演示</h2>
        <nav className="space-y-1">
          {navItems.map(item => {
            const active = location.pathname === item.path || (item.path === '/arch/compare' && location.pathname === '/arch');
            return (
              <button
                key={item.path}
                onClick={() => navigate(item.path)}
                className={`w-full text-left px-3 py-2 rounded-lg text-sm flex items-center gap-2 transition-colors ${
                  active
                    ? 'bg-blue-50 text-blue-700 font-medium'
                    : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                }`}
              >
                <span>{item.icon}</span>
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </aside>

      {/* Content */}
      <main className="flex-1 p-6 overflow-auto">
        {children}
      </main>
    </div>
  );
};

export default ArchLayout;
