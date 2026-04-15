package com.ehs.domain.service;

import com.ehs.domain.model.Document;
import com.ehs.domain.repository.DocumentRepository;
import java.util.List;

/**
 * 文档领域服务 - 跨实体的领域逻辑
 *
 * DDD Domain Service: 不属于单个实体的领域逻辑
 */
public class DocumentDomainService {

    private final DocumentRepository documentRepository;

    public DocumentDomainService(DocumentRepository documentRepository) {
        this.documentRepository = documentRepository;
    }

    /**
     * 文档入库 - 包含分块逻辑
     */
    public Document ingestDocument(String title, String content, Document.DocumentType type) {
        // 领域逻辑：文档分块
        List<Document.Chunk> chunks = chunkDocument(content);

        Document document = new Document(
                null,  // ID 由仓储生成
                title,
                content,
                type,
                chunks,
                java.time.Instant.now(),
                java.time.Instant.now()
        );

        return documentRepository.save(document);
    }

    /**
     * 文档分块逻辑 - 简单的按段落分块
     * 实际生产环境应该用更复杂的策略（如按语义、固定长度重叠等）
     */
    private List<Document.Chunk> chunkDocument(String content) {
        String[] paragraphs = content.split("\\n\\n");
        int startIndex = 0;

        return java.util.Arrays.stream(paragraphs)
                .filter(p -> !p.isBlank())
                .map(p -> {
                    Document.Chunk chunk = new Document.Chunk(
                            p.trim(),
                            startIndex,
                            startIndex + p.length(),
                            java.util.Map.of()
                    );
                    startIndex += p.length() + 2; // +2 for \n\n
                    return chunk;
                })
                .toList();
    }
}
