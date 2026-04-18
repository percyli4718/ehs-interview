# EHS Python AI Service - Multi-stage build

# ============ 构建阶段 ============
FROM python:3.11-slim AS builder

WORKDIR /app

# 安装构建依赖（使用清华 Debian 镜像）
RUN sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装到 /data/pythonlib（SDB 数据盘）
RUN mkdir -p /data/pythonlib
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    -i https://pypi.tuna.tsinghua.edu.cn/simple \
    --target=/data/pythonlib

# ============ 运行阶段 ============
FROM python:3.11-slim AS runtime

WORKDIR /app

# 从 /data/pythonlib 复制已安装的 Python 包
COPY --from=builder /data/pythonlib /usr/local/lib/python3.11/site-packages

# 复制应用代码
COPY ai_service/ ./ai_service/
COPY scripts/ ./scripts/

# 创建非 root 用户
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 50051 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "ai_service.server:app", "--host", "0.0.0.0", "--port", "8000"]
