package com.ehs.domain.model;

import java.time.Instant;
import java.util.List;
import java.util.Map;

/**
 * 文档实体 - 知识检索限界上下文
 *
 * DDD Entity: 有唯一标识和生命周期
 */
public class Document {
    private final DocumentId id;
    private final String title;
    private final String content;
    private final DocumentType type;
    private final List<Chunk> chunks;
    private final Instant createdAt;
    private final Instant updatedAt;

    public Document(DocumentId id, String title, String content, DocumentType type,
                    List<Chunk> chunks, Instant createdAt, Instant updatedAt) {
        this.id = id;
        this.title = title;
        this.content = content;
        this.type = type;
        this.chunks = chunks;
        this.createdAt = createdAt;
        this.updatedAt = updatedAt;
    }

    // Value Object
    public record Chunk(String content, int startIndex, int endIndex, Map<String, Object> metadata) {}

    // Enum
    public enum DocumentType {
        POLICY,           // 制度文档
        EMERGENCY_PLAN,   // 应急预案
        EQUIPMENT,        // 设备台账
        INCIDENT_REPORT   // 事件报告
    }

    public DocumentId id() { return id; }
    public String title() { return title; }
    public String content() { return content; }
    public DocumentType type() { return type; }
    public List<Chunk> chunks() { return chunks; }
    public Instant createdAt() { return createdAt; }
    public Instant updatedAt() { return updatedAt; }
}
