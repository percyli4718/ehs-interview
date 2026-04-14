import React, { useState } from 'react';
import axios from 'axios';

interface Document {
  id: string;
  content: string;
  score: number;
  source: string;
}

const RAGSearch: React.FC = () => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const response = await axios.post('http://localhost:8080/api/rag/retrieve', {
        query,
        top_k: 10,
        sources: ['es', 'milvus', 'neo4j']
      });
      setResults(response.data.documents);
    } catch (err) {
      setError('检索失败：' + (err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const getSourceColor = (source: string) => {
    const colors: Record<string, string> = {
      es: 'bg-blue-100 text-blue-800',
      milvus: 'bg-green-100 text-green-800',
      neo4j: 'bg-purple-100 text-purple-800'
    };
    return colors[source] || 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="max-w-4xl mx-auto">
      <h2 className="text-2xl font-bold mb-4">GraphRAG 检索</h2>

      <form onSubmit={handleSearch} className="mb-8">
        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="输入查询，如：消防安全管理规定"
            className="flex-1 p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
          >
            {loading ? '检索中...' : '检索'}
          </button>
        </div>
      </form>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4">
          {error}
        </div>
      )}

      {results.length > 0 && (
        <div className="space-y-4">
          <h3 className="text-lg font-semibold">检索结果 ({results.length})</h3>
          {results.map((doc, index) => (
            <div key={doc.id} className="bg-white p-4 rounded-lg shadow">
              <div className="flex justify-between items-start mb-2">
                <span className="text-sm text-gray-500">#{index + 1} - {doc.id}</span>
                <span className={`px-2 py-1 rounded text-xs ${getSourceColor(doc.source)}`}>
                  {doc.source}
                </span>
              </div>
              <p className="text-gray-800">{doc.content}</p>
              <p className="text-sm text-gray-500 mt-2">评分：{doc.score.toFixed(3)}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default RAGSearch;
