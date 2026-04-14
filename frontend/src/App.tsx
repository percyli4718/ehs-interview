import React from 'react';
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import RAGSearch from './pages/RAGSearch';
import Health from './pages/Health';
import ScenarioDemo from './pages/ScenarioDemo';

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-100">
        <nav className="bg-blue-600 text-white p-4">
          <div className="container mx-auto flex justify-between">
            <h1 className="text-xl font-bold">EHS 智能安保决策中台</h1>
            <div className="space-x-4">
              <Link to="/" className="hover:underline">RAG 检索</Link>
              <Link to="/demo" className="hover:underline">场景演示</Link>
              <Link to="/health" className="hover:underline">健康检查</Link>
            </div>
          </div>
        </nav>

        <main className="container mx-auto p-4">
          <Routes>
            <Route path="/" element={<RAGSearch />} />
            <Route path="/demo" element={<ScenarioDemo />} />
            <Route path="/health" element={<Health />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
};

export default App;
