import { Span, Experiment } from './types';

// ─── Trace 数据（17 个，覆盖 2026-04-15 ~ 2026-04-23） ──────────────

export const traces: Span[] = [
  {
    id: 'trace-001', name: '仓库火灾应急问答检索', type: 'rag', startTime: 0, endTime: 2161, status: 'success',
    children: [
      { id: 'span-001a', name: 'es_bm25_search', type: 'tool', startTime: 100, endTime: 380, status: 'success', metadata: { hits: '15', latency: '280ms' } },
      { id: 'span-001b', name: 'milvus_vector_search', type: 'embedding', startTime: 120, endTime: 620, status: 'success', metadata: { top_k: '5', latency: '500ms', model: 'bge-large-zh-v1.5' } },
      { id: 'span-001c', name: 'neo4j_graph_search', type: 'tool', startTime: 150, endTime: 850, status: 'success', metadata: { nodes: '12', latency: '700ms' } },
      { id: 'span-001d', name: 'cross_encoder_rerank', type: 'chain', startTime: 860, endTime: 1100, status: 'success', metadata: { reranked: '8', model: 'bge-reranker-large' } },
      { id: 'span-001e', name: 'llm_generate', type: 'llm', startTime: 1110, endTime: 2100, status: 'success', metadata: { model: 'qwen-plus', tokens: '1247', latency: '990ms', temperature: '0.3' } },
    ],
  },
  {
    id: 'trace-002', name: '危化品泄漏处置决策', type: 'chain', startTime: 0, endTime: 5420, status: 'success',
    children: [
      { id: 'span-002a', name: 'risk_perception', type: 'chain', startTime: 100, endTime: 890, status: 'success', metadata: { risk_level: 'high', chemical: '硫酸' } },
      { id: 'span-002b', name: 'plan_retrieval', type: 'rag', startTime: 900, endTime: 2600, status: 'success', metadata: { plans_found: '4' } },
      { id: 'span-002c', name: 'path_planning', type: 'llm', startTime: 2610, endTime: 4200, status: 'success', metadata: { steps: '6', model: 'qwen-plus' } },
      { id: 'span-002d', name: 'resource_dispatch', type: 'tool', startTime: 4200, endTime: 5400, status: 'success', metadata: { resources: '危化品处置队,环保监测' } },
    ],
  },
  {
    id: 'trace-003', name: '电气火灾隐患排查', type: 'rag', startTime: 0, endTime: 1890, status: 'success',
    children: [
      { id: 'span-003a', name: 'es_bm25_search', type: 'tool', startTime: 80, endTime: 320, status: 'success', metadata: { hits: '8', latency: '240ms' } },
      { id: 'span-003b', name: 'milvus_vector_search', type: 'embedding', startTime: 100, endTime: 580, status: 'success', metadata: { top_k: '5', latency: '480ms' } },
      { id: 'span-003c', name: 'neo4j_graph_search', type: 'tool', startTime: 120, endTime: 720, status: 'success', metadata: { nodes: '5', latency: '600ms' } },
      { id: 'span-003d', name: 'llm_generate', type: 'llm', startTime: 730, endTime: 1850, status: 'success', metadata: { model: 'qwen-plus', tokens: '980', latency: '1120ms' } },
    ],
  },
  {
    id: 'trace-004', name: 'Milvus 连接超时故障', type: 'rag', startTime: 0, endTime: 3100, status: 'error',
    children: [
      { id: 'span-004a', name: 'es_bm25_search', type: 'tool', startTime: 100, endTime: 480, status: 'success', metadata: { hits: '15', latency: '380ms' } },
      { id: 'span-004b', name: 'milvus_vector_search', type: 'embedding', startTime: 120, endTime: 2800, status: 'error', metadata: { error: 'connection timeout after 2680ms', latency: '2680ms' } },
    ],
  },
  {
    id: 'trace-005', name: '机械伤害应急预案检索', type: 'rag', startTime: 0, endTime: 1650, status: 'success',
    children: [
      { id: 'span-005a', name: 'es_bm25_search', type: 'tool', startTime: 60, endTime: 290, status: 'success', metadata: { hits: '10', latency: '230ms' } },
      { id: 'span-005b', name: 'milvus_vector_search', type: 'embedding', startTime: 80, endTime: 510, status: 'success', metadata: { top_k: '3', latency: '430ms' } },
      { id: 'span-005c', name: 'rerank_and_merge', type: 'chain', startTime: 520, endTime: 780, status: 'success', metadata: { merged_results: '6' } },
      { id: 'span-005d', name: 'llm_generate', type: 'llm', startTime: 790, endTime: 1620, status: 'success', metadata: { model: 'qwen-turbo', tokens: '876', latency: '830ms' } },
    ],
  },
  {
    id: 'trace-006', name: '高空坠落疏散路径规划', type: 'chain', startTime: 0, endTime: 4200, status: 'success',
    children: [
      { id: 'span-006a', name: 'location_detection', type: 'tool', startTime: 50, endTime: 350, status: 'success', metadata: { floor: '5F', zone: 'B区' } },
      { id: 'span-006b', name: 'evacuation_route_rag', type: 'rag', startTime: 360, endTime: 1800, status: 'success', metadata: { routes_found: '3' } },
      { id: 'span-006c', name: 'llm_generate', type: 'llm', startTime: 1810, endTime: 3100, status: 'success', metadata: { model: 'qwen-plus', tokens: '1523', latency: '1290ms' } },
      { id: 'span-006d', name: 'notification_dispatch', type: 'tool', startTime: 3110, endTime: 4180, status: 'success', metadata: { channels: '广播,短信,APP推送' } },
    ],
  },
  {
    id: 'trace-007', name: '消防资源智能调度', type: 'chain', startTime: 0, endTime: 3650, status: 'success',
    children: [
      { id: 'span-007a', name: 'resource_inventory_query', type: 'tool', startTime: 100, endTime: 600, status: 'success', metadata: { resources: '消防车×3,灭火器×50' } },
      { id: 'span-007b', name: 'deployment_plan', type: 'llm', startTime: 610, endTime: 2200, status: 'success', metadata: { model: 'qwen-plus', tokens: '1100', latency: '1590ms' } },
      { id: 'span-007c', name: 'task_assign', type: 'tool', startTime: 2210, endTime: 3600, status: 'success', metadata: { assignments: '5' } },
    ],
  },
  {
    id: 'trace-008', name: '多模态巡检图像分析', type: 'embedding', startTime: 0, endTime: 5890, status: 'success',
    children: [
      { id: 'span-008a', name: 'image_preprocess', type: 'tool', startTime: 50, endTime: 450, status: 'success', metadata: { images: '12', resolution: '1920x1080' } },
      { id: 'span-008b', name: 'clip_embedding', type: 'embedding', startTime: 460, endTime: 3200, status: 'success', metadata: { model: 'clip-vit-large', latency: '2740ms' } },
      { id: 'span-008c', name: 'anomaly_detection', type: 'chain', startTime: 3210, endTime: 4800, status: 'success', metadata: { anomalies: '2', confidence: '0.87' } },
      { id: 'span-008d', name: 'llm_generate', type: 'llm', startTime: 4810, endTime: 5850, status: 'success', metadata: { model: 'qwen-vl-plus', tokens: '2340', latency: '1040ms' } },
    ],
  },
  {
    id: 'trace-009', name: '每日安全巡检报告生成', type: 'llm', startTime: 0, endTime: 2800, status: 'success',
    children: [
      { id: 'span-009a', name: 'data_aggregation', type: 'tool', startTime: 100, endTime: 1200, status: 'success', metadata: { sources: '8', records: '156' } },
      { id: 'span-009b', name: 'llm_generate', type: 'llm', startTime: 1210, endTime: 2780, status: 'success', metadata: { model: 'qwen-plus', tokens: '3200', latency: '1570ms' } },
    ],
  },
  {
    id: 'trace-010', name: '有限空间作业风险评估', type: 'rag', startTime: 0, endTime: 2450, status: 'success',
    children: [
      { id: 'span-010a', name: 'knowledge_retrieval', type: 'rag', startTime: 100, endTime: 1200, status: 'success', metadata: { docs: '6', sources: '规程,案例' } },
      { id: 'span-010b', name: 'risk_scoring', type: 'chain', startTime: 1210, endTime: 1800, status: 'success', metadata: { risk_score: '7.2/10' } },
      { id: 'span-010c', name: 'llm_generate', type: 'llm', startTime: 1810, endTime: 2420, status: 'success', metadata: { model: 'qwen-plus', tokens: '1650', latency: '610ms' } },
    ],
  },
  {
    id: 'trace-011', name: 'Neo4j 查询慢故障', type: 'rag', startTime: 0, endTime: 8200, status: 'error',
    children: [
      { id: 'span-011a', name: 'es_bm25_search', type: 'tool', startTime: 100, endTime: 350, status: 'success', metadata: { hits: '12' } },
      { id: 'span-011b', name: 'milvus_vector_search', type: 'embedding', startTime: 360, endTime: 900, status: 'success', metadata: { top_k: '5' } },
      { id: 'span-011c', name: 'neo4j_graph_search', type: 'tool', startTime: 910, endTime: 7800, status: 'error', metadata: { error: 'query timeout after 6890ms', query: 'MATCH (n:Emergency)-[:RELATED_TO]->(m) RETURN m' } },
    ],
  },
  {
    id: 'trace-012', name: '员工安全培训问答', type: 'llm', startTime: 0, endTime: 1350, status: 'success',
    children: [
      { id: 'span-012a', name: 'intent_classification', type: 'chain', startTime: 50, endTime: 380, status: 'success', metadata: { intent: 'knowledge_qa', confidence: '0.94' } },
      { id: 'span-012b', name: 'llm_generate', type: 'llm', startTime: 390, endTime: 1320, status: 'success', metadata: { model: 'qwen-turbo', tokens: '520', latency: '930ms' } },
    ],
  },
  {
    id: 'trace-013', name: '动火作业审批辅助决策', type: 'chain', startTime: 0, endTime: 4800, status: 'success',
    children: [
      { id: 'span-013a', name: 'permit_check', type: 'tool', startTime: 100, endTime: 800, status: 'success', metadata: { permit_id: 'HW-20260420-003' } },
      { id: 'span-013b', name: 'compliance_retrieval', type: 'rag', startTime: 810, endTime: 2100, status: 'success', metadata: { rules: '12', matched: '8' } },
      { id: 'span-013c', name: 'llm_generate', type: 'llm', startTime: 2110, endTime: 3600, status: 'success', metadata: { model: 'qwen-plus', tokens: '1890', latency: '1490ms' } },
      { id: 'span-013d', name: 'approval_recommendation', type: 'tool', startTime: 3610, endTime: 4780, status: 'success', metadata: { recommendation: '批准', conditions: '3' } },
    ],
  },
  {
    id: 'trace-014', name: '应急预案版本对比', type: 'rag', startTime: 0, endTime: 3200, status: 'success',
    children: [
      { id: 'span-014a', name: 'document_diff', type: 'tool', startTime: 100, endTime: 900, status: 'success', metadata: { versions: 'v2.3 vs v2.4', changes: '23' } },
      { id: 'span-014b', name: 'impact_analysis', type: 'llm', startTime: 910, endTime: 2500, status: 'success', metadata: { model: 'qwen-plus', tokens: '2100', latency: '1590ms' } },
      { id: 'span-014c', name: 'notification_gen', type: 'tool', startTime: 2510, endTime: 3180, status: 'success', metadata: { recipients: '45' } },
    ],
  },
  {
    id: 'trace-015', name: 'BGE Embedding 批量生成', type: 'embedding', startTime: 0, endTime: 12400, status: 'success',
    children: [
      { id: 'span-015a', name: 'batch_split', type: 'chain', startTime: 50, endTime: 200, status: 'success', metadata: { batch_size: '64', total: '1024' } },
      { id: 'span-015b', name: 'embedding_batch_0', type: 'embedding', startTime: 210, endTime: 4500, status: 'success', metadata: { batch: '0/16', model: 'bge-large-zh-v1.5' } },
      { id: 'span-015c', name: 'embedding_batch_1', type: 'embedding', startTime: 210, endTime: 4600, status: 'success', metadata: { batch: '1/16', model: 'bge-large-zh-v1.5' } },
      { id: 'span-015d', name: 'embedding_batch_15', type: 'embedding', startTime: 210, endTime: 11800, status: 'success', metadata: { batch: '15/16', model: 'bge-large-zh-v1.5' } },
      { id: 'span-015e', name: 'milvus_upsert', type: 'tool', startTime: 11810, endTime: 12380, status: 'success', metadata: { inserted: '1024', latency: '570ms' } },
    ],
  },
  {
    id: 'trace-016', name: '台风天气预警联动处置', type: 'chain', startTime: 0, endTime: 6100, status: 'success',
    children: [
      { id: 'span-016a', name: 'weather_api_call', type: 'tool', startTime: 50, endTime: 650, status: 'success', metadata: { level: '橙色预警', wind: '10级' } },
      { id: 'span-016b', name: 'impact_assessment', type: 'rag', startTime: 660, endTime: 2400, status: 'success', metadata: { affected_areas: '4', risk_level: 'high' } },
      { id: 'span-016c', name: 'action_plan_gen', type: 'llm', startTime: 2410, endTime: 4200, status: 'success', metadata: { model: 'qwen-plus', tokens: '2800', latency: '1790ms' } },
      { id: 'span-016d', name: 'multi_channel_alert', type: 'tool', startTime: 4210, endTime: 6080, status: 'success', metadata: { channels: '短信,广播,对讲机,APP', sent: '328' } },
    ],
  },
  {
    id: 'trace-017', name: '安全巡检 SOP 自动生成', type: 'llm', startTime: 0, endTime: 3800, status: 'success',
    children: [
      { id: 'span-017a', name: 'template_retrieval', type: 'tool', startTime: 50, endTime: 400, status: 'success', metadata: { templates: '5' } },
      { id: 'span-017b', name: 'context_assembly', type: 'chain', startTime: 410, endTime: 900, status: 'success', metadata: { context_items: '12' } },
      { id: 'span-017c', name: 'llm_generate', type: 'llm', startTime: 910, endTime: 3200, status: 'success', metadata: { model: 'qwen-plus', tokens: '4200', latency: '2290ms' } },
      { id: 'span-017d', name: 'quality_check', type: 'tool', startTime: 3210, endTime: 3780, status: 'success', metadata: { checks_passed: '8/8' } },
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
  {
    name: 'prompt_optimization_round_1', status: 'completed',
    params: { prompt_id: 'risk_perception', rounds: '10', strategy: 'few-shot', model: 'qwen-plus' },
    metrics: { faithfulness: 0.87, context_recall: 0.82, context_precision: 0.79, answer_relevance: 0.91 },
    createdAt: '2026-04-18 08:00:00',
  },
  {
    name: 'qlora_finetune_qwen7b_v1', status: 'completed',
    params: { model: 'Qwen2.5-7B-Instruct', epochs: '3', lr: '2e-4', rank: '16', alpha: '32', batch_size: '4' },
    metrics: { train_loss: 0.0234, eval_loss: 0.0312, perplexity: 12.5, faithfulness: 0.89 },
    createdAt: '2026-04-19 10:00:00',
  },
  {
    name: 'qlora_finetune_qwen7b_v2', status: 'completed',
    params: { model: 'Qwen2.5-7B-Instruct', epochs: '5', lr: '1e-4', rank: '32', alpha: '64', batch_size: '8' },
    metrics: { train_loss: 0.0189, eval_loss: 0.0267, perplexity: 10.2, faithfulness: 0.92 },
    createdAt: '2026-04-20 08:00:00',
  },
  {
    name: 'rag-hybrid-search-ab', status: 'failed',
    params: { model: 'BGE-large-zh-v1.5', top_k: '10', threshold: '0.65', rerank: 'false' },
    metrics: { faithfulness: 0.65, context_recall: 0.88, context_precision: 0.58, answer_relevance: 0.62 },
    createdAt: '2026-04-21 14:00:00',
  },
  {
    name: 'prompt_optimization_round_3', status: 'running',
    params: { prompt_id: 'evacuation_route', rounds: '15', strategy: 'cot', model: 'qwen-plus' },
    metrics: { faithfulness: 0.88, context_recall: 0.84, context_precision: 0.82, answer_relevance: 0.90 },
    createdAt: '2026-04-22 09:00:00',
  },
];

export const tokenUsage = [
  { time: '04-15', input: 18500, output: 7200, cost_usd: 0.052 },
  { time: '04-16', input: 22300, output: 9100, cost_usd: 0.064 },
  { time: '04-17', input: 19800, output: 8400, cost_usd: 0.057 },
  { time: '04-18', input: 25600, output: 11200, cost_usd: 0.074 },
  { time: '04-19', input: 14200, output: 5800, cost_usd: 0.041 },
  { time: '04-20', input: 12100, output: 4900, cost_usd: 0.035 },
  { time: '04-21', input: 28400, output: 12800, cost_usd: 0.082 },
  { time: '04-22', input: 31200, output: 14500, cost_usd: 0.091 },
  { time: '04-23', input: 27800, output: 13200, cost_usd: 0.083 },
  { time: '04-24', input: 9800, output: 4100, cost_usd: 0.029 },
];

export const latencyDistribution = [
  { range: 'P50', average: 850, yesterday: 720, today: 680 },
  { range: 'P75', average: 1450, yesterday: 1380, today: 1200 },
  { range: 'P90', average: 2800, yesterday: 3100, today: 2650 },
  { range: 'P95', average: 4200, yesterday: 4500, today: 3800 },
  { range: 'P99', average: 6800, yesterday: 7200, today: 6100 },
];

export const agentEvalScores = {
  toolCallAccuracy: 0.88,
  workflowCompleteness: 0.92,
  responseRelevance: 0.85,
  selfReflection: 0.78,
  safetyScore: 0.94,
  costEfficiency: 0.72,
};

// Agent 评估时间序列（用于趋势图）
export const agentEvalTrend = [
  { date: '04-15', toolCallAccuracy: 0.78, workflowCompleteness: 0.82, responseRelevance: 0.75, selfReflection: 0.68, safetyScore: 0.88, costEfficiency: 0.65 },
  { date: '04-16', toolCallAccuracy: 0.80, workflowCompleteness: 0.84, responseRelevance: 0.77, selfReflection: 0.70, safetyScore: 0.89, costEfficiency: 0.67 },
  { date: '04-17', toolCallAccuracy: 0.82, workflowCompleteness: 0.85, responseRelevance: 0.79, selfReflection: 0.72, safetyScore: 0.90, costEfficiency: 0.68 },
  { date: '04-18', toolCallAccuracy: 0.83, workflowCompleteness: 0.87, responseRelevance: 0.80, selfReflection: 0.73, safetyScore: 0.91, costEfficiency: 0.69 },
  { date: '04-19', toolCallAccuracy: 0.84, workflowCompleteness: 0.88, responseRelevance: 0.81, selfReflection: 0.74, safetyScore: 0.92, costEfficiency: 0.70 },
  { date: '04-20', toolCallAccuracy: 0.85, workflowCompleteness: 0.89, responseRelevance: 0.82, selfReflection: 0.75, safetyScore: 0.92, costEfficiency: 0.70 },
  { date: '04-21', toolCallAccuracy: 0.86, workflowCompleteness: 0.90, responseRelevance: 0.83, selfReflection: 0.76, safetyScore: 0.93, costEfficiency: 0.71 },
  { date: '04-22', toolCallAccuracy: 0.87, workflowCompleteness: 0.91, responseRelevance: 0.84, selfReflection: 0.77, safetyScore: 0.93, costEfficiency: 0.71 },
  { date: '04-23', toolCallAccuracy: 0.88, workflowCompleteness: 0.92, responseRelevance: 0.85, selfReflection: 0.78, safetyScore: 0.94, costEfficiency: 0.72 },
];

// Prompt 模板版本历史
export interface PromptVersion {
  id: string;
  promptName: string;
  version: string;
  status: 'active' | 'archived' | 'draft';
  faithfulness: number;
  contextRecall: number;
  answerRelevance: number;
  tokensAvg: number;
  latencyAvg: number;
  changedBy: string;
  changeNote: string;
  createdAt: string;
}

export const promptVersions: PromptVersion[] = [
  {
    id: 'pv-001', promptName: 'risk_perception', version: 'v1.0.0', status: 'archived',
    faithfulness: 0.72, contextRecall: 0.68, answerRelevance: 0.78, tokensAvg: 1200, latencyAvg: 1800,
    changedBy: '张三', changeNote: '初始版本：基于零样本提示', createdAt: '2026-04-15 09:00:00',
  },
  {
    id: 'pv-002', promptName: 'risk_perception', version: 'v1.1.0', status: 'archived',
    faithfulness: 0.79, contextRecall: 0.74, answerRelevance: 0.84, tokensAvg: 1450, latencyAvg: 1950,
    changedBy: '张三', changeNote: '增加 3 个 few-shot 示例', createdAt: '2026-04-16 14:00:00',
  },
  {
    id: 'pv-003', promptName: 'risk_perception', version: 'v1.2.0', status: 'archived',
    faithfulness: 0.83, contextRecall: 0.78, answerRelevance: 0.87, tokensAvg: 1680, latencyAvg: 2100,
    changedBy: '李四', changeNote: '引入 Chain-of-Thought 推理引导', createdAt: '2026-04-18 10:30:00',
  },
  {
    id: 'pv-004', promptName: 'risk_perception', version: 'v1.3.0', status: 'active',
    faithfulness: 0.87, contextRecall: 0.82, answerRelevance: 0.91, tokensAvg: 1820, latencyAvg: 2200,
    changedBy: '李四', changeNote: '增加安全约束检查 + 结构化输出格式', createdAt: '2026-04-20 16:00:00',
  },
  {
    id: 'pv-005', promptName: 'evacuation_route', version: 'v1.0.0', status: 'archived',
    faithfulness: 0.68, contextRecall: 0.62, answerRelevance: 0.72, tokensAvg: 2200, latencyAvg: 2800,
    changedBy: '王五', changeNote: '初始版本：疏散路径规划基础模板', createdAt: '2026-04-17 11:00:00',
  },
  {
    id: 'pv-006', promptName: 'evacuation_route', version: 'v1.1.0', status: 'active',
    faithfulness: 0.78, contextRecall: 0.74, answerRelevance: 0.82, tokensAvg: 2500, latencyAvg: 3100,
    changedBy: '王五', changeNote: '增加楼层/区域上下文 + 多出口优先级', createdAt: '2026-04-21 09:00:00',
  },
  {
    id: 'pv-007', promptName: 'resource_dispatch', version: 'v1.0.0', status: 'active',
    faithfulness: 0.81, contextRecall: 0.76, answerRelevance: 0.85, tokensAvg: 1100, latencyAvg: 1600,
    changedBy: '张三', changeNote: '初始版本：资源调度决策模板', createdAt: '2026-04-19 15:00:00',
  },
  {
    id: 'pv-008', promptName: 'incident_report', version: 'v1.0.0', status: 'draft',
    faithfulness: 0.65, contextRecall: 0.60, answerRelevance: 0.70, tokensAvg: 3500, latencyAvg: 3200,
    changedBy: '李四', changeNote: '草稿：事故报告自动生成模板', createdAt: '2026-04-23 10:00:00',
  },
];
