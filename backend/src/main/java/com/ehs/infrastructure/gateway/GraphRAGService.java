package com.ehs.infrastructure.gateway;

import com.ehs.application.query.KnowledgeRetrieveQuery;
import com.ehs.interfaces.dto.RetrieveResultDTO;

/**
 * GraphRAG 服务网关 - 基础设施层
 *
 * 负责调用 Python AI 服务的 GraphRAG 能力（通过 gRPC）
 */
public interface GraphRAGService {

    /**
     * 三路召回检索
     *
     * @param query 查询语句
     * @param topK 返回结果数量
     * @param sources 召回源 ["es", "milvus", "neo4j"]
     * @return 检索结果
     */
    RetrieveResultDTO retrieve(String query, int topK, java.util.List<String> sources);

    /**
     * 文档向量化
     */
    void embedDocument(String documentId, String content);

    /**
     * 实体抽取
     */
    void extractEntities(String documentId);
}
