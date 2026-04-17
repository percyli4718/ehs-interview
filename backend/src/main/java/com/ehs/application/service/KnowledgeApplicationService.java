package com.ehs.application.service;

import com.ehs.application.command.KnowledgeIngestCommand;
import com.ehs.application.query.KnowledgeRetrieveQuery;
import com.ehs.domain.model.Document;
import com.ehs.domain.service.DocumentDomainService;
import com.ehs.infrastructure.gateway.GraphRAGService;
import com.ehs.interfaces.dto.DocumentDTO;
import com.ehs.interfaces.dto.RetrieveResultDTO;
import org.springframework.stereotype.Service;

import java.util.List;

/**
 * 知识应用服务 - 应用层
 *
 * COLA Application Service: 协调领域对象完成业务任务
 */
@Service
public class KnowledgeApplicationService {

    private final DocumentDomainService documentDomainService;
    private final GraphRAGService graphRAGService;  // 外部服务网关

    public KnowledgeApplicationService(DocumentDomainService documentDomainService,
                                       GraphRAGService graphRAGService) {
        this.documentDomainService = documentDomainService;
        this.graphRAGService = graphRAGService;
    }

    /**
     * 文档入库
     */
    public DocumentDTO ingest(KnowledgeIngestCommand command) {
        Document document = documentDomainService.ingestDocument(
                command.title(),
                command.content(),
                Document.DocumentType.valueOf(command.type())
        );

        return toDTO(document);
    }

    /**
     * 知识检索 - 三路召回
     */
    public RetrieveResultDTO retrieve(KnowledgeRetrieveQuery query) {
        return graphRAGService.retrieve(query.query(), query.topK(), query.sources());
    }

    private DocumentDTO toDTO(Document document) {
        return new DocumentDTO(
                document.id().toString(),
                document.title(),
                document.content(),
                document.type().name(),
                document.chunks().size(),
                document.createdAt()
        );
    }
}
