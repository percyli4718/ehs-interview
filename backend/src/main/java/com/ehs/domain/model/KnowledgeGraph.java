package com.ehs.domain.model;

import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * 知识图谱实体 - 知识检索限界上下文
 */
public class KnowledgeGraph {
    private final GraphId id;
    private final List<Entity> entities;
    private final List<Relation> relations;

    public KnowledgeGraph(GraphId id, List<Entity> entities, List<Relation> relations) {
        this.id = id;
        this.entities = entities;
        this.relations = relations;
    }

    // Value Object: 实体
    public record Entity(String entityId, String label, Map<String, Object> properties) {}

    // Value Object: 关系
    public record Relation(String relationId, String fromEntityId, String toEntityId, String type) {}

    public GraphId id() { return id; }
    public List<Entity> entities() { return entities; }
    public List<Relation> relations() { return relations; }

    /**
     * 根据实体 ID 查找实体
     */
    public Entity findEntityById(String entityId) {
        return entities.stream()
                .filter(e -> e.entityId().equals(entityId))
                .findFirst()
                .orElse(null);
    }

    /**
     * 查找实体的所有出边关系
     */
    public List<Relation> findOutgoingRelations(String entityId) {
        return relations.stream()
                .filter(r -> r.fromEntityId().equals(entityId))
                .toList();
    }
}
