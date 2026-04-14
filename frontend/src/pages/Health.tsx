import React, { useState, useEffect } from 'react';
import axios from 'axios';

interface ServiceStatus {
  elasticsearch: boolean;
  milvus: boolean;
  neo4j: boolean;
}

interface HealthResponse {
  status: string;
  version: string;
  services: ServiceStatus;
}

const Health: React.FC = () => {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const response = await axios.get('http://localhost:8080/health');
        setHealth(response.data);
      } catch (err) {
        setError('健康检查失败：' + (err as Error).message);
      } finally {
        setLoading(false);
      }
    };
    checkHealth();
  }, []);

  const StatusIcon: React.FC<{ healthy: boolean }> = ({ healthy }) => (
    <span className={`inline-block w-3 h-3 rounded-full ${healthy ? 'bg-green-500' : 'bg-red-500'}`} />
  );

  if (loading) return <div className="text-center py-8">加载中...</div>;

  return (
    <div className="max-w-2xl mx-auto">
      <h2 className="text-2xl font-bold mb-6">服务健康状态</h2>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4">
          {error}
        </div>
      )}

      {health && (
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex justify-between items-center mb-6">
            <span className="text-lg font-semibold">整体状态</span>
            <span className={`px-4 py-2 rounded-full text-white ${
              health.status === 'healthy' ? 'bg-green-500' : 'bg-yellow-500'
            }`}>
              {health.status === 'healthy' ? '健康' : '部分服务异常'}
            </span>
          </div>

          <div className="space-y-4">
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
              <span>Elasticsearch</span>
              <div className="flex items-center gap-2">
                <StatusIcon healthy={health.services.elasticsearch} />
                <span className={health.services.elasticsearch ? 'text-green-600' : 'text-red-600'}>
                  {health.services.elasticsearch ? '正常' : '异常'}
                </span>
              </div>
            </div>

            <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
              <span>Milvus</span>
              <div className="flex items-center gap-2">
                <StatusIcon healthy={health.services.milvus} />
                <span className={health.services.milvus ? 'text-green-600' : 'text-red-600'}>
                  {health.services.milvus ? '正常' : '异常'}
                </span>
              </div>
            </div>

            <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
              <span>Neo4j</span>
              <div className="flex items-center gap-2">
                <StatusIcon healthy={health.services.neo4j} />
                <span className={health.services.neo4j ? 'text-green-600' : 'text-red-600'}>
                  {health.services.neo4j ? '正常' : '异常'}
                </span>
              </div>
            </div>
          </div>

          <p className="text-sm text-gray-500 mt-6">版本：{health.version}</p>
        </div>
      )}
    </div>
  );
};

export default Health;
