package com.ehs.interfaces.dto;

import java.util.List;
import java.util.Map;

/**
 * 检索结果 DTO - 用户接口层数据传输对象
 */
public record RetrieveResultDTO(
        List<RetrievedDocument> documents,
        float latencyMs,
        Map<String, Integer> sourceCounts
) {
    public record RetrievedDocument(
            String id,
            String content,
            float score,
            String source  // es, milvus, neo4j
    ) {}
}
