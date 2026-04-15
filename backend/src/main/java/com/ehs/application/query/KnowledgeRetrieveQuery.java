package com.ehs.application.query;

import java.util.List;

/**
 * 知识检索 Query - 应用层输入
 *
 * COLA Query: 读操作查询
 */
public class KnowledgeRetrieveQuery {
    private final String query;
    private final int topK;
    private final List<String> sources;  // es, milvus, neo4j

    public KnowledgeRetrieveQuery(String query, int topK, List<String> sources) {
        this.query = query;
        this.topK = topK;
        this.sources = sources;
    }

    public String query() { return query; }
    public int topK() { return topK; }
    public List<String> sources() { return sources; }
}
