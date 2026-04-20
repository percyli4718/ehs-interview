"""
MultimodalEnhancer — converts MultimodalContext into structured query parameters
for three-path GraphRAG retrieval (Neo4j, ES, Milvus).
"""
from dataclasses import dataclass
from typing import List

from ai_service.multimodal.image_captioner import MultimodalContext


@dataclass
class MultimodalEnhancedQuery:
    """Enhanced multimodal query parameters for three-path retrieval."""
    neo4j_hazards: List[str]
    es_user_query: str
    es_hazard_terms: List[str]
    es_object_terms: List[str]
    milvus_enhanced_query: str
    es_hazard_boost: float = 2.0
    es_object_boost: float = 1.5


class MultimodalEnhancer:
    """Converts MultimodalContext into structured query parameters for each retriever."""

    @staticmethod
    def enhance(query: str, context: MultimodalContext) -> MultimodalEnhancedQuery:
        hazards = list(dict.fromkeys(context.hazards))
        objects = list(dict.fromkeys(context.objects))

        milvus_parts = [query]
        if context.summary:
            milvus_parts.append(context.summary)
        if objects:
            milvus_parts.append(f"Objects: {', '.join(objects)}")
        if context.actions:
            milvus_parts.append(f"Actions: {', '.join(context.actions)}")
        if hazards:
            milvus_parts.append(f"Hazards: {', '.join(hazards)}")

        return MultimodalEnhancedQuery(
            neo4j_hazards=hazards,
            es_user_query=query,
            es_hazard_terms=hazards,
            es_object_terms=objects,
            milvus_enhanced_query=". ".join(milvus_parts),
        )
