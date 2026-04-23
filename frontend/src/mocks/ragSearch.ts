// Mock data for RAGSearch page — used when ?mock=true

interface MockDocument {
  id: string;
  content: string;
  score: number;
  source: string;
  multimodal_context: string | null;
}

export interface MockRAGResults {
  documents: MockDocument[];
  multimodal_summary: string | null;
  latency_ms: number;
  total: number;
}

export const mockRAGResults: MockRAGResults = {
  documents: [
    {
      id: 'mock-001',
      content:
        '仓库火灾应急处理流程：1) 立即启动火灾报警系统 2) 拨打119火警电话 3) 使用灭火器进行初期灭火 4) 组织人员有序疏散 5) 关闭仓库电源 6) 等待消防队到达并配合处置',
      score: 0.95,
      source: 'es',
      multimodal_context: '来自安全手册第3章：仓库安全管理',
    },
    {
      id: 'mock-002',
      content:
        '化学品泄漏应急响应：发现泄漏后，立即隔离泄漏区域，佩戴适当的防护装备，使用吸附材料处理泄漏物，将废弃物放入专用容器，报告安全主管并记录事故详情。',
      score: 0.87,
      source: 'milvus',
      multimodal_context: '来自化学品管理数据库',
    },
    {
      id: 'mock-003',
      content:
        '安全巡检标准流程：每日巡检包括消防设施检查、电气线路检查、安全通道畅通检查、危险品存储检查、监控设备运行状态检查等五个方面。',
      score: 0.72,
      source: 'neo4j',
      multimodal_context: 'GraphRAG 知识图谱关联结果',
    },
    {
      id: 'mock-004',
      content:
        '监控摄像头盲区分析：根据仓库平面图分析，当前监控覆盖率为92%，主要盲区位于仓库西北角货架后方和装卸平台侧门区域，建议增设2个高清摄像头。',
      score: 0.65,
      source: 'image',
      multimodal_context: '图片OCR提取文本：仓库安全评估报告 2024-Q3',
    },
    {
      id: 'mock-005',
      content:
        '消防安全培训视频摘要：本视频详细介绍了灭火器的使用方法（提、拔、握、压四字诀）、消火栓的操作流程以及火灾逃生时的低姿匍匐前进技巧。',
      score: 0.58,
      source: 'video',
      multimodal_context: '视频关键帧文本提取 + 语音转文字',
    },
  ],
  multimodal_summary:
    '根据多模态检索结果，找到5条相关安全规程和应急处理指南。主要涉及仓库火灾应急处理、化学品泄漏响应、安全巡检流程、监控覆盖分析以及消防培训资料。建议优先参考火灾应急处理流程（相关度95%），同时关注化学品泄漏响应的标准化操作程序。',
  latency_ms: 342,
  total: 5,
};
