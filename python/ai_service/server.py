"""
FastAPI 服务器入口
提供 AI 服务 HTTP API
"""
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from .config import server_config
from .health import health_check
from .utils.logging_config import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    setup_logging(level="INFO", json_format=True)
    yield
    # 关闭时清理资源


app = FastAPI(
    title="EHS AI Service",
    description="EHS 智能安保决策中台 - AI 服务",
    version=server_config.version,
    lifespan=lifespan
)


@app.get("/health")
async def health_endpoint():
    """健康检查端点"""
    return await health_check()


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "EHS AI Service",
        "version": server_config.version,
        "status": "running"
    }


@app.get("/ready")
async def ready_check():
    """就绪检查 - 仅当所有依赖健康时才返回成功"""
    health = await health_check()

    if health["status"] == "healthy":
        return {"status": "ready"}
    else:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "dependencies_unhealthy"}
        )
