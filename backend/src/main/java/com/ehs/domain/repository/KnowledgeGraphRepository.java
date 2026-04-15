package com.ehs.domain.repository;

import com.ehs.domain.model.KnowledgeGraph;
import com.ehs.domain.model.GraphId;

/**
 * 知识图谱仓储接口 - 领域层定义
 */
public interface KnowledgeGraphRepository {

    /**
     * 根据 ID 查找图谱
     */
    KnowledgeGraph findById(GraphId id);

    /**
     * 保存图谱
     */
    KnowledgeGraph save(KnowledgeGraph graph);

    /**
     * 添加实体
     */
    void addEntity(GraphId graphId, KnowledgeGraph.Entity entity);

    /**
     * 添加关系
     */
    void addRelation(GraphId graphId, KnowledgeGraph.Relation relation);

    /**
     * 图谱检索 - 根据实体查找关联关系
     */
    KnowledgeGraph.Relation findRelationsByEntity(String entityId);
}
