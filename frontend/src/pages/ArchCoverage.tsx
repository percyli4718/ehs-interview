import React, { useState, useEffect } from 'react';
import axios from 'axios';
import ArchLayout from '../components/ArchLayout';

// ─── Type Definitions ───────────────────────────────────────────────

interface CoverageItem {
  name: string;
  status: 'done' | 'in-progress' | 'missing';
  description: string;
  details?: string[];
  files?: string[];
}

interface CoverageResponse {
  coverage: CoverageItem[];
}

type FilterMode = 'all' | 'done' | 'missing' | 'in-progress';

// ─── Main Component ─────────────────────────────────────────────────

const ArchCoverage: React.FC = () => {
  const [items, setItems] = useState<CoverageItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterMode>('all');
  const [expandedId, setExpandedId] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await axios.get<CoverageResponse>('/api/infra/coverage');
        setItems(res.data.coverage);
      } catch (err) {
        setError(`Failed to load coverage data: ${err instanceof Error ? err.message : 'Unknown error'}`);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const total = items.length || 1;
  const done = items.filter(i => i.status === 'done');
  const inProgress = items.filter(i => i.status === 'in-progress');
  const missing = items.filter(i => i.status === 'missing');
  const filtered = filter === 'all' ? items : items.filter(i => i.status === filter);

  const statusConfig = {
    done: { label: '已有', color: 'text-green-700 bg-green-50 border-green-200', dot: 'bg-green-500' },
    'in-progress': { label: '进行中', color: 'text-amber-700 bg-amber-50 border-amber-200', dot: 'bg-amber-500' },
    missing: { label: '缺失', color: 'text-red-700 bg-red-50 border-red-200', dot: 'bg-red-500' },
  };

  return (
    <ArchLayout>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">覆盖分析</h1>
        <p className="text-gray-500 text-sm mt-1">简历能力 vs 代码实现 — 面试风险可视化</p>
      </div>

      {error && (
        <div className="mb-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
          <button onClick={() => setError(null)} className="ml-3 text-red-500 hover:text-red-700">关闭</button>
        </div>
      )}

      {loading ? (
        <div className="text-center py-20 text-gray-400 text-sm">加载中...</div>
      ) : (
        <>
          {/* Progress Overview */}
          <div className="grid grid-cols-3 gap-4 mb-6">
            <div className="bg-green-50 border border-green-200 rounded-xl p-4 text-center">
              <div className="text-3xl font-bold text-green-700">{done.length}</div>
              <div className="text-sm text-green-600 mt-1">✅ 已有</div>
            </div>
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-center">
              <div className="text-3xl font-bold text-amber-700">{inProgress.length}</div>
              <div className="text-sm text-amber-600 mt-1">🔄 进行中</div>
            </div>
            <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-center">
              <div className="text-3xl font-bold text-red-700">{missing.length}</div>
              <div className="text-sm text-red-600 mt-1">⚠️ 缺失</div>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="mb-6">
            <div className="flex justify-between text-sm text-gray-600 mb-2">
              <span>总完成度</span>
              <span>{done.length}/{items.length} ({Math.round((done.length / total) * 100)}%)</span>
            </div>
            <div className="h-3 bg-gray-200 rounded-full overflow-hidden flex">
              <div className="bg-green-500 h-full" style={{ width: `${(done.length / total) * 100}%` }} />
              <div className="bg-amber-500 h-full" style={{ width: `${(inProgress.length / total) * 100}%` }} />
              <div className="bg-red-400 h-full" style={{ width: `${(missing.length / total) * 100}%` }} />
            </div>
            <div className="flex gap-4 text-xs text-gray-500 mt-2">
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-green-500 inline-block" />已有</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-amber-500 inline-block" />进行中</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-red-400 inline-block" />缺失</span>
            </div>
          </div>

          {/* Filter */}
          <div className="flex gap-2 mb-4">
            {(['all', 'done', 'in-progress', 'missing'] as FilterMode[]).map(mode => (
              <button
                key={mode}
                onClick={() => setFilter(mode)}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                  filter === mode
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }`}
              >
                {mode === 'all' ? '全部' : statusConfig[mode].label} ({mode === 'all' ? items.length : items.filter(i => i.status === mode).length})
              </button>
            ))}
          </div>

          {/* Items List */}
          <div className="space-y-2">
            {filtered.map(item => {
              const cfg = statusConfig[item.status];
              const expanded = expandedId === item.name;
              return (
                <div key={item.name} className={`border rounded-lg overflow-hidden transition-all ${expanded ? cfg.color : 'bg-white border-gray-200'}`}>
                  <button
                    onClick={() => setExpandedId(expanded ? null : item.name)}
                    className="w-full text-left px-4 py-3 flex items-center gap-3"
                  >
                    <span className={`w-2.5 h-2.5 rounded-full ${cfg.dot} shrink-0`} />
                    <span className="flex-1 font-medium text-sm">{item.name}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${cfg.color.replace('border-', 'bg-').split(' ')[1]} ${cfg.color.split(' ')[0]}`}>
                      {cfg.label}
                    </span>
                    <span className="text-gray-400 text-xs">{expanded ? '▲' : '▼'}</span>
                  </button>
                  {expanded && (
                    <div className="px-4 pb-4 border-t pt-3">
                      <p className="text-sm text-gray-600 mb-2">{item.description}</p>
                      {item.details && (
                        <div className="space-y-1 mt-2">
                          <div className="text-xs font-medium text-gray-500">补充内容:</div>
                          {item.details.map((d, i) => (
                            <div key={i} className="text-xs text-gray-600 ml-2">• {d}</div>
                          ))}
                        </div>
                      )}
                      {item.files && (
                        <div className="mt-2">
                          <div className="text-xs font-medium text-gray-500">相关文件:</div>
                          <div className="flex flex-wrap gap-1 mt-1">
                            {item.files.map((f, i) => (
                              <code key={i} className="text-xs bg-gray-100 px-1.5 py-0.5 rounded">{f}</code>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </>
      )}
    </ArchLayout>
  );
};

export default ArchCoverage;
