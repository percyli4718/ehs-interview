"""
FastAPI 服务器入口
提供 AI 服务 HTTP API
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

from .config import server_config
from .health import health_check
from .utils.logging_config import setup_logging
from .utils.scenario_generator import list_scenarios, get_scenario, generate_random_scenario, scenario_to_dict
from .agents.workflow import create_four_level_agent_workflow
from .agents.state import AgentState, TaskState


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


# ============ 场景数据 API ============

class ScenarioResponse(BaseModel):
    """场景响应模型"""
    scenarios: List[Dict[str, str]]


@app.get("/api/scenarios", response_model=ScenarioResponse)
async def get_all_scenarios():
    """获取所有可用场景"""
    return {"scenarios": list_scenarios()}


@app.get("/api/scenarios/{scenario_id}")
async def get_scenario_detail(scenario_id: str):
    """获取指定场景详情"""
    scenario = get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    return scenario_to_dict(scenario)


@app.post("/api/scenarios/random")
async def generate_random():
    """生成随机场景"""
    scenario = generate_random_scenario()
    return scenario_to_dict(scenario)


# ============ 四级 Agent 决策 API ============

class DecisionRequest(BaseModel):
    """决策请求"""
    scenario_id: Optional[str] = None
    incident_type: Optional[str] = None
    incident_level: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    sensor_data: Optional[Dict[str, Any]] = None


class DecisionResponse(BaseModel):
    """决策响应"""
    task_id: str
    status: str
    messages: List[str]
    incident_type: Optional[str]
    incident_level: Optional[str]
    retrieved_plans: Optional[List[Dict]]
    evacuation_route: Optional[List[Dict]]
    resources: Optional[List[Dict]]


@app.post("/api/agent/decide", response_model=DecisionResponse)
async def agent_decide(request: DecisionRequest):
    """
    四级 Agent 决策接口

    流程：
    1. 风险感知 → 2. 预案检索 → 3. 路径规划 → 4. 资源调度
    """
    # 构建初始状态
    if request.scenario_id:
        scenario = get_scenario(request.scenario_id)
        if not scenario:
            raise HTTPException(status_code=404, detail="Scenario not found")
        initial_context = {
            "sensor_data": {
                "temperature": scenario.sensor_data.temperature,
                "smoke": scenario.sensor_data.smoke,
                "gas": scenario.sensor_data.gas,
            },
            "location": scenario.location,
        }
        incident_type = scenario.incident_type
        incident_level = scenario.incident_level
    else:
        initial_context = {
            "sensor_data": request.sensor_data or {"temperature": 25, "smoke": 0, "gas": 0},
            "location": request.location or {"x": 0, "y": 0},
        }
        incident_type = request.incident_type or "fire"
        incident_level = request.incident_level or "IV"

    initial_state: AgentState = {
        "task_id": f"task-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "current_state": TaskState.RISK_PERCEPTION,
        "messages": [],
        "context": initial_context,
        "iteration_count": 0,
        "error": None,
    }

    # 执行四级 Agent 工作流
    try:
        workflow = create_four_level_agent_workflow()
        result = workflow.invoke(initial_state)

        return {
            "task_id": result["task_id"],
            "status": "completed",
            "messages": result["messages"],
            "incident_type": result["context"].get("incident_type"),
            "incident_level": result["context"].get("incident_level"),
            "retrieved_plans": result["context"].get("retrieved_plans"),
            "evacuation_route": result["context"].get("evacuation_route"),
            "resources": result["context"].get("resources"),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
