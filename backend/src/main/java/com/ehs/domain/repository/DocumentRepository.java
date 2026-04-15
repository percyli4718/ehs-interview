package com.ehs.domain.repository;

import com.ehs.domain.model.Document;
import com.ehs.domain.model.DocumentId;
import java.util.List;
import java.util.Optional;

/**
 * 文档仓储接口 - 领域层定义
 *
 * DDD Repository Pattern: 仓储接口在领域层，实现在基础设施层
 */
public interface DocumentRepository {

    /**
     * 根据 ID 查找文档
     */
    Optional<Document> findById(DocumentId id);

    /**
     * 保存文档
     */
    Document save(Document document);

    /**
     * 删除文档
     */
    void deleteById(DocumentId id);

    /**
     * 根据类型查找文档
     */
    List<Document> findByType(Document.DocumentType type);

    /**
     * 全文检索
     */
    List<Document> searchByKeyword(String keyword, int limit);
}
