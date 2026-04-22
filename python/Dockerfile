# EHS Python AI Service - Multi-stage build with layer caching

# ============ 基础镜像（CUDA + PyTorch 预装）============
# 可选：从 NVIDIA 基础镜像开始，跳过 ~600MB CUDA 包下载
# FROM nvidia/cuda:12.4.1-runtime-ubuntu22.04 AS cuda-base
# RUN apt-get update && apt-get install -y python3.11 python3.11-venv && rm -rf /var/lib/apt/lists/*
# 生产环境用上面这个，当前用 python:3.11-slim 作为开发测试

# ============ 构建阶段 ============
FROM python:3.11-slim AS builder

WORKDIR /app

# 1. 系统依赖（很少变动，缓存友好）
RUN sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && apt-get install -y \
    gcc g++ \
    && rm -rf /var/lib/apt/lists/*

# 2. 复制 requirements.txt 并安装依赖（requirements.txt 不变时复用缓存）
COPY requirements.txt .
RUN mkdir -p /data/pythonlib && \
    pip install --no-cache-dir -r requirements.txt \
    -i https://pypi.tuna.tsinghua.edu.cn/simple \
    --target=/data/pythonlib

# ============ 运行阶段 ============
FROM python:3.11-slim AS runtime

WORKDIR /app

# 从构建阶段复制 Python 包
COPY --from=builder /data/pythonlib /usr/local/lib/python3.11/site-packages

# 复制应用代码（代码变动只重建最后一步）
COPY ai_service/ ./ai_service/
COPY scripts/ ./scripts/

# 创建非 root 用户
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 50051 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "ai_service.server:app", "--host", "0.0.0.0", "--port", "8000"]
