import React, { useState, useEffect } from 'react';
import axios from 'axios';
import ArchLayout from '../components/ArchLayout';

// ─── Type Definitions ───────────────────────────────────────────────

interface PromptSummary {
  id: string;
  name: string;
  version: string;
  description: string;
  quality_score: number;
  is_active: boolean;
}

interface PromptDetail extends PromptSummary {
  content: string;
}

interface PromptVersion {
  version: string;
  content: string;
  description: string;
  quality_score: number;
  is_active: boolean;
  created_at: string;
}

interface RenderResponse {
  rendered: string;
}

type LoadingState = 'idle' | 'loading-list' | 'loading-detail' | 'loading-render';

// ─── Main Page Component ────────────────────────────────────────────

const ArchPrompts: React.FC = () => {
  const [prompts, setPrompts] = useState<PromptSummary[]>([]);
  const [selectedPromptId, setSelectedPromptId] = useState<string | null>(null);
  const [selectedPrompt, setSelectedPrompt] = useState<PromptDetail | null>(null);
  const [versions, setVersions] = useState<PromptVersion[]>([]);
  const [renderedOutput, setRenderedOutput] = useState<string>('');
  const [renderVarsText, setRenderVarsText] = useState('');
  const [loading, setLoading] = useState<LoadingState>('idle');
  const [error, setError] = useState<string | null>(null);
  const [renderError, setRenderError] = useState<string | null>(null);

  // Fetch prompt list
  useEffect(() => {
    const fetchPrompts = async () => {
      setLoading('loading-list');
      setError(null);
      try {
        const res = await axios.get('/api/prompts');
        setPrompts(res.data.prompts || []);
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Failed to fetch prompts';
        setError(`Failed to load prompts: ${msg}`);
      } finally {
        setLoading(l => (l === 'loading-list' ? 'idle' : l));
      }
    };
    fetchPrompts();
  }, []);

  // Fetch detail + versions when a prompt is selected
  const handleSelectPrompt = async (promptId: string) => {
    if (selectedPromptId === promptId) {
      setSelectedPromptId(null);
      setSelectedPrompt(null);
      setVersions([]);
      setRenderVarsText('');
      setRenderedOutput('');
      return;
    }
    setSelectedPromptId(promptId);
    setSelectedPrompt(null);
    setVersions([]);
    setRenderVarsText('');
    setRenderedOutput('');
    setRenderError(null);
    setLoading('loading-detail');

    try {
      const [detailRes, versionsRes] = await Promise.all([
        axios.get(`/api/prompts/${promptId}`),
        axios.get(`/api/prompts/${promptId}/versions`),
      ]);
      setSelectedPrompt(detailRes.data);
      setVersions(versionsRes.data.versions || []);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to fetch details';
      setError(`Failed to load prompt details: ${msg}`);
    } finally {
      setLoading(l => (l === 'loading-detail' ? 'idle' : l));
    }
  };

  // Render the prompt with user-provided variables
  const handleRender = async () => {
    if (!selectedPromptId) return;
    setLoading('loading-render');
    setRenderError(null);
    setRenderedOutput('');

    let variables: Record<string, string> = {};
    if (renderVarsText.trim()) {
      try {
        variables = JSON.parse(renderVarsText);
      } catch {
        setRenderError('JSON 格式无效，请检查语法');
        setLoading(l => (l === 'loading-render' ? 'idle' : l));
        return;
      }
    }

    try {
      const res = await axios.post<RenderResponse>(
        `/api/prompts/${selectedPromptId}/render`,
        { variables },
      );
      setRenderedOutput(res.data.rendered);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to render';
      setRenderError(`Render failed: ${msg}`);
    } finally {
      setLoading(l => (l === 'loading-render' ? 'idle' : l));
    }
  };

  // ─── Derived Data ──────────────────────────────────────────────────

  const totalCount = prompts.length;
  const activeCount = prompts.filter(p => p.is_active).length;
  const avgQuality = totalCount > 0
    ? (prompts.reduce((sum, p) => sum + p.quality_score, 0) / totalCount).toFixed(2)
    : '0.00';
  // Estimate total versions: sum up version numbers (each prompt's version indicates count)
  const totalVersions = prompts.reduce((sum, p) => {
    const v = parseInt(p.version, 10);
    return sum + (isNaN(v) ? 1 : v);
  }, 0);

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">Prompt 管理</h1>
        <p className="text-gray-500 text-sm mt-1">Prompt 版本管理 · 质量评分 · 模板渲染</p>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="mb-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
          <button onClick={() => setError(null)} className="ml-3 text-red-500 hover:text-red-700">
            关闭
          </button>
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        <SummaryCard label="模板总数" value={totalCount.toString()} icon="📋" />
        <SummaryCard label="活跃版本" value={activeCount.toString()} icon="✅" />
        <SummaryCard label="平均质量评分" value={avgQuality} icon="🎯" />
        <SummaryCard label="版本总数" value={totalVersions.toString()} icon="📑" />
      </div>

      {/* Prompt List */}
      <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden mb-6">
        <div className="px-4 py-3 border-b border-gray-200">
          <span className="text-sm font-medium text-gray-700">Prompt 列表</span>
        </div>
        {loading === 'loading-list' ? (
          <div className="px-4 py-8 text-center text-gray-400 text-sm">加载中...</div>
        ) : prompts.length === 0 ? (
          <div className="px-4 py-8 text-center text-gray-400 text-sm">暂无 Prompt 数据</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 text-gray-600 text-left">
                <th className="px-4 py-3 font-medium">ID</th>
                <th className="px-4 py-3 font-medium">名称</th>
                <th className="px-4 py-3 font-medium">版本</th>
                <th className="px-4 py-3 font-medium">描述</th>
                <th className="px-4 py-3 font-medium text-center">质量评分</th>
                <th className="px-4 py-3 font-medium text-center">状态</th>
                <th className="px-4 py-3 font-medium w-10"></th>
              </tr>
            </thead>
            <tbody>
              {prompts.map(p => (
                <tr
                  key={p.id}
                  className={`border-t hover:bg-gray-50 cursor-pointer transition-colors ${
                    selectedPromptId === p.id ? 'bg-blue-50' : ''
                  }`}
                  onClick={() => handleSelectPrompt(p.id)}
                >
                  <td className="px-4 py-2.5 font-mono text-xs text-gray-500">{truncate(p.id, 20)}</td>
                  <td className="px-4 py-2.5 font-medium text-gray-800">{p.name}</td>
                  <td className="px-4 py-2.5 font-mono text-xs">{p.version}</td>
                  <td className="px-4 py-2.5 text-gray-500 text-xs max-w-[200px] truncate">{p.description}</td>
                  <td className="px-4 py-2.5 text-center">
                    <QualityBadge score={p.quality_score} />
                  </td>
                  <td className="px-4 py-2.5 text-center">
                    <span
                      className={`px-2 py-0.5 rounded text-xs font-medium ${
                        p.is_active
                          ? 'bg-green-100 text-green-700'
                          : 'bg-gray-100 text-gray-500'
                      }`}
                    >
                      {p.is_active ? '活跃' : '非活跃'}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-gray-400 text-xs text-center">
                    {selectedPromptId === p.id ? '▲' : '▼'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Prompt Detail Panel */}
      {selectedPrompt && loading !== 'loading-detail' && (
        <div className="space-y-6">
          {/* Prompt Content */}
          <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
              <div>
                <span className="text-sm font-medium text-gray-700">Prompt 内容</span>
                <span className="ml-2 text-xs text-gray-400">{selectedPrompt.version}</span>
              </div>
              <div className="flex items-center gap-3 text-xs text-gray-500">
                <span>质量: </span>
                <QualityBadge score={selectedPrompt.quality_score} />
                <span className={`ml-2 px-2 py-0.5 rounded font-medium ${
                  selectedPrompt.is_active
                    ? 'bg-green-100 text-green-700'
                    : 'bg-gray-100 text-gray-500'
                }`}>
                  {selectedPrompt.is_active ? '活跃' : '非活跃'}
                </span>
              </div>
            </div>
            <div className="px-4 py-3">
              <pre className="bg-gray-100 text-gray-800 text-sm font-mono p-4 rounded-lg max-h-[400px] overflow-auto whitespace-pre-wrap border border-gray-200">
                {selectedPrompt.content}
              </pre>
            </div>
            {selectedPrompt.description && (
              <div className="px-4 py-2 border-t border-gray-100 text-xs text-gray-500">
                描述: {selectedPrompt.description}
              </div>
            )}
          </div>

          {/* Version History */}
          <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-200">
              <span className="text-sm font-medium text-gray-700">版本历史</span>
              <span className="ml-2 text-xs text-gray-400">({versions.length} 个版本)</span>
            </div>
            <div className="max-h-64 overflow-y-auto">
              {versions.length === 0 ? (
                <div className="px-4 py-6 text-center text-gray-400 text-sm">暂无版本数据</div>
              ) : (
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 text-gray-600 text-left sticky top-0">
                      <th className="px-4 py-2.5 font-medium">版本</th>
                      <th className="px-4 py-2.5 font-medium">描述</th>
                      <th className="px-4 py-2.5 font-medium text-center">质量</th>
                      <th className="px-4 py-2.5 font-medium text-center">状态</th>
                      <th className="px-4 py-2.5 font-medium">创建时间</th>
                    </tr>
                  </thead>
                  <tbody>
                    {versions.map(v => (
                      <tr
                        key={v.version}
                        className={`border-t ${
                          v.version === selectedPrompt.version ? 'bg-blue-50' : ''
                        }`}
                      >
                        <td className="px-4 py-2 font-mono text-xs">{v.version}</td>
                        <td className="px-4 py-2 text-gray-500 text-xs max-w-[250px] truncate">{v.description}</td>
                        <td className="px-4 py-2 text-center">
                          <QualityBadge score={v.quality_score} />
                        </td>
                        <td className="px-4 py-2 text-center">
                          {v.is_active && (
                            <span className="text-xs text-green-600 font-medium">当前</span>
                          )}
                        </td>
                        <td className="px-4 py-2 text-gray-500 text-xs">{v.created_at}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>

          {/* Render Section */}
          <div className="bg-white rounded-xl shadow border border-gray-200 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-200">
              <span className="text-sm font-medium text-gray-700">模板渲染</span>
            </div>
            <div className="p-4">
              <div>
                <label className="text-xs text-gray-500 mb-1 block">
                  JSON 变量（例如：{"{\"incident_type\": \"fire\"}"}）
                </label>
                <textarea
                  value={renderVarsText}
                  onChange={e => setRenderVarsText(e.target.value)}
                  placeholder='{"incident_type": "fire", "location": "building_a"}'
                  className="w-full h-20 px-3 py-2 text-sm font-mono border border-gray-300 rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
              <div className="flex items-center gap-2 mt-3">
                <button
                  onClick={handleRender}
                  disabled={loading === 'loading-render'}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading === 'loading-render' ? '渲染中...' : '渲染'}
                </button>
                {renderedOutput && (
                  <button
                    onClick={() => { setRenderedOutput(''); setRenderVarsText(''); setRenderError(null); }}
                    className="px-3 py-2 text-sm text-gray-500 hover:text-gray-700 transition-colors"
                  >
                    清除
                  </button>
                )}
              </div>

              {/* Render Error */}
              {renderError && (
                <div className="mt-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
                  {renderError}
                </div>
              )}

              {/* Render Output */}
              {renderedOutput && (
                <div className="mt-4">
                  <div className="text-xs font-medium text-gray-600 mb-2">渲染结果:</div>
                  <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                    <pre className="text-gray-800 text-sm font-mono whitespace-pre-wrap break-words leading-relaxed">
                      {renderedOutput}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </ArchLayout>
  );
};

// ─── Helper ─────────────────────────────────────────────────────────

function truncate(str: string, max: number): string {
  return str.length > max ? str.slice(0, max) + '...' : str;
}

// ─── Sub-Components ─────────────────────────────────────────────────

const SummaryCard: React.FC<{ label: string; value: string; icon: string }> = ({ label, value, icon }) => (
  <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm hover:shadow-md transition-shadow">
    <div className="flex items-center justify-between mb-2">
      <span className="text-xs text-gray-500">{label}</span>
      <span className="text-lg">{icon}</span>
    </div>
    <div className="text-2xl font-bold text-gray-800">{value}</div>
  </div>
);

const QualityBadge: React.FC<{ score: number }> = ({ score }) => {
  const color = score >= 0.8 ? 'text-green-600 bg-green-50' : score >= 0.6 ? 'text-yellow-600 bg-yellow-50' : 'text-red-600 bg-red-50';
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${color}`}>
      {score.toFixed(2)}
    </span>
  );
};

export default ArchPrompts;
