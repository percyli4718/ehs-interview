"""
多模态数据处理模块 — GraphRAG 增强

支持从图像/视频中提取结构化场景描述，
注入为 GraphRAG 检索的额外上下文。
"""
from .image_captioner import MultimodalContext, ImageCaptioner
from .video_captioner import VideoCaptioner
from .processor import MultimodalProcessor

__all__ = [
    "MultimodalContext",
    "ImageCaptioner",
    "VideoCaptioner",
    "MultimodalProcessor",
]
