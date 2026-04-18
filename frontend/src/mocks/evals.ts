import { EvalResult } from './types';

export const evalResults: EvalResult[] = [
  { id: 'eval-1', timestamp: '2026-04-10 10:00', faithfulness: 0.72, contextRecall: 0.65, contextPrecision: 0.70, answerRelevance: 0.78, toolCallAccuracy: 0.80, workflowCompleteness: 0.85, passed: true },
  { id: 'eval-2', timestamp: '2026-04-11 14:30', faithfulness: 0.78, contextRecall: 0.70, contextPrecision: 0.73, answerRelevance: 0.82, toolCallAccuracy: 0.82, workflowCompleteness: 0.88, passed: true },
  { id: 'eval-3', timestamp: '2026-04-12 09:15', faithfulness: 0.68, contextRecall: 0.62, contextPrecision: 0.65, answerRelevance: 0.75, toolCallAccuracy: 0.78, workflowCompleteness: 0.82, passed: false },
  { id: 'eval-4', timestamp: '2026-04-13 16:45', faithfulness: 0.82, contextRecall: 0.75, contextPrecision: 0.78, answerRelevance: 0.85, toolCallAccuracy: 0.88, workflowCompleteness: 0.92, passed: true },
  { id: 'eval-5', timestamp: '2026-04-14 11:20', faithfulness: 0.80, contextRecall: 0.73, contextPrecision: 0.76, answerRelevance: 0.83, toolCallAccuracy: 0.85, workflowCompleteness: 0.90, passed: true },
  { id: 'eval-6', timestamp: '2026-04-15 10:00', faithfulness: 0.85, contextRecall: 0.79, contextPrecision: 0.81, answerRelevance: 0.88, toolCallAccuracy: 0.90, workflowCompleteness: 0.94, passed: true },
  { id: 'eval-7', timestamp: '2026-04-16 14:30', faithfulness: 0.83, contextRecall: 0.77, contextPrecision: 0.79, answerRelevance: 0.86, toolCallAccuracy: 0.88, workflowCompleteness: 0.92, passed: true },
  { id: 'eval-8', timestamp: '2026-04-17 09:00', faithfulness: 0.82, contextRecall: 0.75, contextPrecision: 0.78, answerRelevance: 0.85, toolCallAccuracy: 0.88, workflowCompleteness: 0.92, passed: true },
];

export const ciGateThresholds = {
  ragas: { faithfulness: 0.7, contextRecall: 0.6, contextPrecision: 0.6, answerRelevance: 0.7 },
  agentEvals: { toolCallAccuracy: 0.8, workflowCompleteness: 0.9 },
};
