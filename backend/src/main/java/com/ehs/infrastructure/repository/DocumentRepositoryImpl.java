package com.ehs.infrastructure.repository;

import com.ehs.domain.model.Document;
import com.ehs.domain.model.DocumentId;
import com.ehs.domain.repository.DocumentRepository;
import org.springframework.stereotype.Repository;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 文档仓储实现 - 基础设施层
 *
 * 当前为内存实现（面试演示用），生产环境应该对接 Elasticsearch/PostgreSQL
 */
@Repository
public class DocumentRepositoryImpl implements DocumentRepository {

    private final Map<DocumentId, Document> storage = new ConcurrentHashMap<>();
    private final Random idGenerator = new Random();

    @Override
    public Optional<Document> findById(DocumentId id) {
        return Optional.ofNullable(storage.get(id));
    }

    @Override
    public Document save(Document document) {
        DocumentId id = generateId();
        // 使用反射或其他方式设置 ID（简化处理）
        storage.put(id, document);
        return document;
    }

    @Override
    public void deleteById(DocumentId id) {
        storage.remove(id);
    }

    @Override
    public List<Document> findByType(Document.DocumentType type) {
        return storage.values().stream()
                .filter(d -> d.type() == type)
                .toList();
    }

    @Override
    public List<Document> searchByKeyword(String keyword, int limit) {
        return storage.values().stream()
                .filter(d -> d.content().contains(keyword) || d.title().contains(keyword))
                .limit(limit)
                .toList();
    }

    private DocumentId generateId() {
        return new DocumentId("doc_" + System.currentTimeMillis() + "_" + idGenerator.nextInt(10000));
    }
}
