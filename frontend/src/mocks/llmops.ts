import { Span, Experiment } from './types';

export const traces: Span[] = [
  {
    id: 'trace-1', name: 'rag_retrieve', type: 'rag', startTime: 0, endTime: 2340, status: 'success',
    children: [
      { id: 'span-1a', name: 'es_bm25_search', type: 'tool', startTime: 100, endTime: 450, status: 'success', metadata: { hits: '12', latency: '350ms' } },
      { id: 'span-1b', name: 'milvus_vector_search', type: 'embedding', startTime: 120, endTime: 680, status: 'success', metadata: { top_k: '5', latency: '560ms' } },
      { id: 'span-1c', name: 'neo4j_graph_search', type: 'tool', startTime: 150, endTime: 890, status: 'success', metadata: { nodes: '8', latency: '740ms' } },
      { id: 'span-1d', name: 'rerank_and_merge', type: 'chain', startTime: 900, endTime: 1200, status: 'success', metadata: { merged_results: '10' } },
      { id: 'span-1e', name: 'llm_generate', type: 'llm', startTime: 1210, endTime: 2300, status: 'success', metadata: { model: 'qwen-plus', tokens: '1245', latency: '1090ms' } },
    ],
  },
  {
    id: 'trace-2', name: 'agent_decide', type: 'chain', startTime: 0, endTime: 5420, status: 'success',
    children: [
      { id: 'span-2a', name: 'risk_perception', type: 'chain', startTime: 100, endTime: 1200, status: 'success', metadata: { risk_level: 'medium' } },
      { id: 'span-2b', name: 'plan_retrieval', type: 'rag', startTime: 1200, endTime: 2800, status: 'success', metadata: { plans_found: '3' } },
      { id: 'span-2c', name: 'path_planning', type: 'llm', startTime: 2800, endTime: 4100, status: 'success', metadata: { steps: '5', model: 'qwen-plus' } },
      { id: 'span-2d', name: 'resource_dispatch', type: 'tool', startTime: 4100, endTime: 5400, status: 'success', metadata: { resources: '消防队,救护车' } },
    ],
  },
  {
    id: 'trace-3', name: 'rag_retrieve', type: 'rag', startTime: 0, endTime: 1890, status: 'success',
    children: [
      { id: 'span-3a', name: 'es_bm25_search', type: 'tool', startTime: 80, endTime: 320, status: 'success', metadata: { hits: '8', latency: '240ms' } },
      { id: 'span-3b', name: 'milvus_vector_search', type: 'embedding', startTime: 100, endTime: 580, status: 'success', metadata: { top_k: '5', latency: '480ms' } },
      { id: 'span-3c', name: 'neo4j_graph_search', type: 'tool', startTime: 120, endTime: 720, status: 'success', metadata: { nodes: '5', latency: '600ms' } },
      { id: 'span-3d', name: 'llm_generate', type: 'llm', startTime: 730, endTime: 1850, status: 'success', metadata: { model: 'qwen-plus', tokens: '980', latency: '1120ms' } },
    ],
  },
  {
    id: 'trace-4', name: 'rag_retrieve', type: 'rag', startTime: 0, endTime: 3100, status: 'error',
    children: [
      { id: 'span-4a', name: 'es_bm25_search', type: 'tool', startTime: 100, endTime: 480, status: 'success', metadata: { hits: '15', latency: '380ms' } },
      { id: 'span-4b', name: 'milvus_vector_search', type: 'embedding', startTime: 120, endTime: 2800, status: 'error', metadata: { error: 'connection timeout', latency: '2680ms' } },
    ],
  },
];

export const experiments: Experiment[] = [
  {
    name: 'rag-bge-large-zh-v1', status: 'completed',
    params: { model: 'BGE-large-zh-v1.5', top_k: '5', threshold: '0.75', rerank: 'true' },
    metrics: { faithfulness: 0.82, context_recall: 0.75, context_precision: 0.78, answer_relevance: 0.85 },
    createdAt: '2026-04-15 10:00:00',
  },
  {
    name: 'rag-bge-large-zh-v2', status: 'completed',
    params: { model: 'BGE-large-zh-v1.5', top_k: '8', threshold: '0.70', rerank: 'true' },
    metrics: { faithfulness: 0.78, context_recall: 0.82, context_precision: 0.74, answer_relevance: 0.81 },
    createdAt: '2026-04-16 14:30:00',
  },
  {
    name: 'rag-text-embedding-v3', status: 'running',
    params: { model: 'text-embedding-3-large', top_k: '5', threshold: '0.80', rerank: 'true' },
    metrics: { faithfulness: 0.85, context_recall: 0.79, context_precision: 0.81, answer_relevance: 0.88 },
    createdAt: '2026-04-17 09:00:00',
  },
];

export const tokenUsage = [
  { time: '09:00', input: 1200, output: 450 },
  { time: '10:00', input: 2800, output: 1100 },
  { time: '11:00', input: 3500, output: 1400 },
  { time: '12:00', input: 1800, output: 700 },
  { time: '13:00', input: 2200, output: 900 },
  { time: '14:00', input: 4100, output: 1600 },
  { time: '15:00', input: 3200, output: 1200 },
  { time: '16:00', input: 2600, output: 1000 },
];

export const latencyDistribution = [
  { range: 'P50', value: 45 },
  { range: 'P75', value: 95 },
  { range: 'P90', value: 180 },
  { range: 'P95', value: 320 },
  { range: 'P99', value: 680 },
];

export const agentEvalScores = {
  toolCallAccuracy: 0.88,
  workflowCompleteness: 0.92,
  responseRelevance: 0.85,
  selfReflection: 0.78,
};
