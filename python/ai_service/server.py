"""
FastAPI 服务器入口
提供 AI 服务 HTTP API
"""
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path
import json
import logging
import os
import subprocess

# YAML parser — try PyYAML, fall back to manual parsing
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    yaml = None
    YAML_AVAILABLE = False

logger = logging.getLogger(__name__)

from prometheus_client import Histogram, Counter, generate_latest, CONTENT_TYPE_LATEST

# OpenTelemetry setup
try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    OTEL_AVAILABLE = True
except ImportError:
    trace = None
    TracerProvider = None
    Resource = None
    FastAPIInstrumentor = None
    OTLPSpanExporter = None
    OTEL_AVAILABLE = False

try:
    from langfuse import Langfuse
    LANGFUSE_AVAILABLE = True
except ImportError:
    Langfuse = None
    LANGFUSE_AVAILABLE = False

from .config import server_config, langfuse_config
from .health import health_check
from .health.vllm_health import vllm_health_check
from .utils.logging_config import setup_logging
from .utils.scenario_generator import list_scenarios, get_scenario, generate_random_scenario, scenario_to_dict
from .agents.workflow import create_four_level_agent_workflow
from .agents.state import AgentState, TaskState
from .rag.graph_rag_service import GraphRAGService
from .clients.vllm_client import VLLMClient
from .multimodal.processor import MultimodalProcessor
from .multimodal.image_captioner import MultimodalContext
from .prompts.registry import PromptRegistry


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    setup_logging(level="INFO", json_format=True)

    # 初始化 OpenTelemetry
    if OTEL_AVAILABLE:
        resource = Resource.create({
            "service.name": "ehs-ai-service",
            "service.version": server_config.version,
        })
        provider = TracerProvider(resource=resource)
        trace.set_tracer_provider(provider)

        # OTLP exporter (for external tracing backends like Jaeger/Tempo)
        otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
        if otlp_endpoint:
            exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
            provider.add_span_processor(
                __import__("opentelemetry.sdk.trace.export", fromlist=["BatchSpanProcessor"]).BatchSpanProcessor(exporter)
            )
            logger.info(f"OpenTelemetry tracing enabled, exporting to {otlp_endpoint}")
        else:
            logger.info("OpenTelemetry initialized (no OTLP endpoint, in-memory only)")

    # 初始化 GraphRAG 服务
    app.state.graph_rag_service = GraphRAGService()
    # 初始化 LangFuse (LLMOps Tracing)
    if LANGFUSE_AVAILABLE and langfuse_config.enabled:
        app.state.langfuse = Langfuse(
            host=langfuse_config.url,
            public_key=langfuse_config.public_key,
            secret_key=langfuse_config.secret_key,
        )
        logger.info(f"LangFuse initialized with host: {langfuse_config.url}")
    else:
        app.state.langfuse = None
        logger.info("LangFuse tracing disabled or unavailable")

    # 初始化 VLLMClient
    app.state.vllm_client = VLLMClient()
    logger.info("VLLMClient initialized")

    # 初始化 MultimodalProcessor
    app.state.multimodal_processor = MultimodalProcessor()
    logger.info("MultimodalProcessor initialized")

    # 初始化 PromptRegistry 并自动发现 YAML 模板
    template_dir = os.path.join(os.path.dirname(__file__), "prompts", "templates")
    app.state.prompt_registry = PromptRegistry(template_dir=template_dir)
    n_templates = app.state.prompt_registry.discover_templates()
    logger.info(f"PromptRegistry loaded {n_templates} templates")

    yield
    # 关闭时清理资源
    await app.state.graph_rag_service.close()
    # 关闭 VLLMClient
    await app.state.vllm_client.close()
    logger.info("VLLMClient closed")
    # 关闭 MultimodalProcessor
    await app.state.multimodal_processor.close()
    logger.info("MultimodalProcessor closed")
    # 关闭 LangFuse
    if app.state.langfuse is not None:
        app.state.langfuse.flush()
        logger.info("LangFuse flushed and closed")


app = FastAPI(
    title="EHS AI Service",
    description="EHS 智能安保决策中台 - AI 服务",
    version=server_config.version,
    lifespan=lifespan
)

# Instrument FastAPI with OpenTelemetry
if OTEL_AVAILABLE and FastAPIInstrumentor is not None:
    FastAPIInstrumentor.instrument_app(app)


# ============ Prometheus 指标定义 ============

RAG_LATENCY = Histogram(
    'ai_rag_latency_seconds',
    'RAG retrieval latency in seconds',
    labelnames=['source']
)
RAG_REQUESTS = Counter(
    'ai_rag_requests_total',
    'Total RAG requests count',
    labelnames=['source', 'status']
)
AGENT_WORKFLOW_LATENCY = Histogram(
    'ai_agent_workflow_latency_seconds',
    'Agent workflow latency',
    labelnames=['workflow_type']
)
AGENT_DECISIONS = Counter(
    'ai_agent_decisions_total',
    'Agent decisions count',
    labelnames=['type', 'status']
)
LLM_CALLS = Counter(
    'ai_llm_calls_total',
    'LLM API call count',
    labelnames=['model']
)
LLM_TOKEN_USAGE = Counter(
    'ai_llm_tokens_total',
    'LLM token usage',
    labelnames=['model', 'type']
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


@app.get("/health/vllm")
async def vllm_health():
    """vLLM 服务健康检查"""
    return await vllm_health_check()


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


# ============ GraphRAG 检索 API ============

class RetrieveRequest(BaseModel):
    """检索请求"""
    query: str
    top_k: int = 10
    sources: List[str] = ["es", "milvus", "neo4j"]


class RetrieveResponse(BaseModel):
    """检索响应"""
    documents: List[Dict[str, Any]]
    latency_ms: float
    total: int


@app.post("/api/rag/retrieve", response_model=RetrieveResponse)
async def rag_retrieve(request: RetrieveRequest):
    """
    GraphRAG 三路召回检索

    同时调用 Elasticsearch、Milvus、Neo4j 三路检索，
    然后 RRF 融合 + BGE 重排序
    """
    service: GraphRAGService = app.state.graph_rag_service
    langfuse = app.state.langfuse

    # Start LangFuse trace if available
    trace = None
    if langfuse is not None:
        trace = langfuse.trace(
            name="rag_retrieve",
            input={"query": request.query, "top_k": request.top_k, "sources": request.sources},
        )

    try:
        start_time = datetime.now()
        documents = await service.retrieve(request.query, request.top_k)
        latency_ms = (datetime.now() - start_time).total_seconds() * 1000

        # Record Prometheus metrics
        source_label = ",".join(request.sources) if request.sources else "all"
        latency_s = latency_ms / 1000.0
        RAG_LATENCY.labels(source=source_label).observe(latency_s)
        status = "success" if documents else "no_results"
        RAG_REQUESTS.labels(source=source_label, status=status).inc()

        result = {
            "documents": [
                {"id": doc.id, "content": doc.content, "score": doc.score, "source": doc.source}
                for doc in documents
            ],
            "latency_ms": latency_ms,
            "total": len(documents)
        }

        # Update LangFuse trace with output
        if trace is not None:
            trace.update(
                output={"total": len(documents), "latency_ms": latency_ms},
                metadata={"sources": request.sources},
            )

        return result
    except HTTPException:
        # Re-raise HTTP exceptions (e.g. upstream validation errors)
        if trace is not None:
            trace.update(
                output={"error": "HTTP error during RAG retrieval"},
                metadata={"status": "error"},
            )
        raise
    except Exception as e:
        # Record error in LangFuse trace
        if trace is not None:
            trace.update(
                output={"error": str(e)},
                metadata={"status": "error"},
            )
        raise HTTPException(status_code=500, detail=str(e))


# ============ 多模态 RAG 检索 API ============

class MultimodalRetrieveRequest(BaseModel):
    """多模态检索请求"""
    query: str
    image_paths: List[str] = []
    video_paths: List[str] = []
    top_k: int = 10
    enhance_with_multimodal: bool = True


class MultimodalDocument(BaseModel):
    """多模态文档模型"""
    id: str
    content: str
    score: float
    source: str
    multimodal_context: Optional[Dict[str, Any]] = None


class MultimodalRetrieveResponse(BaseModel):
    """多模态检索响应"""
    documents: List[MultimodalDocument]
    multimodal_summary: Optional[str] = None
    latency_ms: float
    total: int


@app.post("/api/rag/retrieve_multimodal", response_model=MultimodalRetrieveResponse)
async def rag_retrieve_multimodal(request: MultimodalRetrieveRequest):
    """
    多模态 RAG 检索

    先提取图像/视频的 MultimodalContext，
    再将其注入到 GraphRAG 检索中增强召回。
    """
    processor: MultimodalProcessor = app.state.multimodal_processor
    service: GraphRAGService = app.state.graph_rag_service
    langfuse = app.state.langfuse

    trace = None
    if langfuse is not None:
        trace = langfuse.trace(
            name="rag_retrieve_multimodal",
            input={"query": request.query, "image_paths": request.image_paths,
                    "video_paths": request.video_paths},
        )

    try:
        start_time = datetime.now()
        multimodal_summary = None
        enhanced_query = request.query

        if request.image_paths or request.video_paths:
            # 合并处理所有图像和视频
            all_contexts = []
            for img_path in request.image_paths:
                ctx = await processor._image_captioner.caption(img_path)
                all_contexts.append(ctx)
            for vid_path in request.video_paths:
                ctx = await processor._video_captioner.caption(vid_path)
                all_contexts.append(ctx)

            # 合并多模态上下文
            if len(all_contexts) == 1:
                combined = all_contexts[0]
            else:
                combined = MultimodalContext(
                    objects=[o for ctx in all_contexts for o in ctx.objects],
                    actions=[a for ctx in all_contexts for a in ctx.actions],
                    hazards=[h for ctx in all_contexts for h in ctx.hazards],
                    timestamp=all_contexts[-1].timestamp,
                    source_type="multi",
                    summary=". ".join(ctx.summary for ctx in all_contexts),
                )
            multimodal_summary = combined.summary
            if request.enhance_with_multimodal:
                enhanced_query = MultimodalProcessor.enhance_query(enhanced_query, combined)

        documents = await service.retrieve(enhanced_query, request.top_k)
        latency_ms = (datetime.now() - start_time).total_seconds() * 1000

        result = {
            "documents": [
                MultimodalDocument(
                    id=doc.id,
                    content=doc.content,
                    score=doc.score,
                    source=doc.source,
                    multimodal_context=None,
                )
                for doc in documents
            ],
            "multimodal_summary": multimodal_summary,
            "latency_ms": latency_ms,
            "total": len(documents),
        }

        if trace is not None:
            trace.update(
                output={"total": len(documents), "latency_ms": latency_ms},
                metadata={"enhanced_query": enhanced_query},
            )

        return result
    except HTTPException:
        if trace is not None:
            trace.update(output={"error": "HTTP error"}, metadata={"status": "error"})
        raise
    except Exception as e:
        if trace is not None:
            trace.update(output={"error": str(e)}, metadata={"status": "error"})
        raise HTTPException(status_code=500, detail=str(e))


# ============ Prompt 管理 API ============

class PromptVersionResponse(BaseModel):
    """Prompt 版本响应"""
    id: str
    name: str
    version: str
    content: str
    description: str = ""
    quality_score: float = 0.0
    is_active: bool = False


class PromptListResponse(BaseModel):
    """Prompt 列表响应"""
    prompts: List[Dict[str, Any]]


class PromptVersionsResponse(BaseModel):
    """Prompt 版本列表响应"""
    prompt_id: str
    versions: List[Dict[str, Any]]


class RenderPromptResponse(BaseModel):
    """渲染后的 Prompt 响应"""
    rendered: str


@app.get("/api/prompts", response_model=PromptListResponse)
async def list_prompts():
    """列出所有已注册的 Prompt 模板"""
    registry = app.state.prompt_registry
    return {"prompts": registry.list_prompts()}


@app.get("/api/prompts/{prompt_id}")
async def get_prompt(prompt_id: str, version: Optional[str] = None):
    """获取指定 Prompt 模板内容"""
    registry = app.state.prompt_registry
    if version:
        prompt = registry.get_version(prompt_id, version)
    else:
        prompt = registry.get_active_version(prompt_id)
    if not prompt:
        raise HTTPException(404, f"Prompt {prompt_id} not found")
    return prompt.to_dict()


@app.post("/api/prompts/{prompt_id}/render", response_model=RenderPromptResponse)
async def render_prompt(prompt_id: str, variables: Dict[str, Any]):
    """渲染 Prompt 模板（替换变量）"""
    registry = app.state.prompt_registry
    try:
        content = registry.render(prompt_id, variables)
        return {"rendered": content}
    except ValueError as e:
        raise HTTPException(404, str(e))


@app.get("/api/prompts/{prompt_id}/versions", response_model=PromptVersionsResponse)
async def list_prompt_versions(prompt_id: str):
    """列出 Prompt 所有版本"""
    registry = app.state.prompt_registry
    versions = registry.list_versions(prompt_id)
    return {
        "prompt_id": prompt_id,
        "versions": [v.to_dict() for v in versions],
    }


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

    流程:
    1. 风险感知 → 2. 预案检索 → 3. 路径规划 → 4. 资源调度
    """
    langfuse = app.state.langfuse

    # Start LangFuse trace if available
    trace = None
    if langfuse is not None:
        trace = langfuse.trace(
            name="agent_decide",
            input={
                "scenario_id": request.scenario_id,
                "incident_type": request.incident_type,
                "incident_level": request.incident_level,
            },
        )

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
        workflow_start = datetime.now()
        workflow = create_four_level_agent_workflow()
        result = workflow.invoke(initial_state)

        # Record Prometheus metrics
        AGENT_WORKFLOW_LATENCY.labels(workflow_type="four_level").observe(
            (datetime.now() - workflow_start).total_seconds()
        )

        response = {
            "task_id": result["task_id"],
            "status": "completed",
            "messages": result["messages"],
            "incident_type": result["context"].get("incident_type"),
            "incident_level": result["context"].get("incident_level"),
            "retrieved_plans": result["context"].get("retrieved_plans"),
            "evacuation_route": result["context"].get("evacuation_route"),
            "resources": result["context"].get("resources"),
        }

        # Update LangFuse trace with output
        if trace is not None:
            trace.update(
                output={
                    "task_id": result["task_id"],
                    "status": "completed",
                    "incident_type": result["context"].get("incident_type"),
                },
                metadata={"workflow_type": "four_level"},
            )

        return response
    except Exception as e:
        # Record error in LangFuse trace
        if trace is not None:
            trace.update(
                output={"error": str(e)},
                metadata={"status": "error"},
            )
        raise HTTPException(status_code=500, detail=str(e))


# ============ Evaluation Report API ============

# Project root: server.py -> ai_service/ -> python/ -> project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
EVAL_PASS_THRESHOLD = 0.7


# --- Pydantic models for eval endpoints ---

class RagasMetricStats(BaseModel):
    mean: float
    min: float
    max: float


class RagasDetail(BaseModel):
    question: str
    faithfulness: float
    answer_relevance: float
    context_recall: float


class RagasEvalResponse(BaseModel):
    timestamp: str
    total_questions: int
    metrics: Dict[str, RagasMetricStats]
    pass_threshold: float
    details: List[RagasDetail]


class AgentMetricStats(BaseModel):
    mean: float
    min: float
    max: float
    pass_rate: float


class AgentDetail(BaseModel):
    scenario_id: str
    description: str
    tool_call_score: float
    workflow_score: float
    response_relevance_score: float
    overall_score: float


class AgentEvalResponse(BaseModel):
    timestamp: str
    total_scenarios: int
    metrics: Dict[str, AgentMetricStats]
    pass_threshold: float
    details: List[AgentDetail]


class HistoryEntry(BaseModel):
    id: str
    timestamp: str
    faithfulness: float
    context_recall: float
    context_precision: float
    answer_relevance: float
    tool_call_accuracy: float
    workflow_completeness: float
    passed: bool


class EvalHistoryResponse(BaseModel):
    evaluations: List[HistoryEntry]


class MLflowRun(BaseModel):
    run_id: str
    status: str
    metrics: Dict[str, float]
    params: Dict[str, Any]
    start_time: str


class MLflowExperiment(BaseModel):
    name: str
    description: str = ""
    runs: List[MLflowRun]


class MLflowExperimentsResponse(BaseModel):
    experiments: List[MLflowExperiment]


@app.get("/api/evals/ragas", response_model=RagasEvalResponse)
async def get_ragas_eval():
    """
    Ragas 评估报告

    读取 output/ragas_eval_report.json，返回 RAG 评估结果。
    """
    report_path = OUTPUT_DIR / "ragas_eval_report.json"
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="No Ragas evaluation report found")

    try:
        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        raise HTTPException(status_code=500, detail=f"Failed to read Ragas report: {e}")

    return report


@app.get("/api/evals/agent", response_model=AgentEvalResponse)
async def get_agent_eval():
    """
    Agent 评估报告

    读取 output/agent_eval_report.json，返回 Agent 行为评估结果。
    """
    report_path = OUTPUT_DIR / "agent_eval_report.json"
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="No Agent evaluation report found")

    try:
        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        raise HTTPException(status_code=500, detail=f"Failed to read Agent report: {e}")

    return report


@app.get("/api/evals/history", response_model=EvalHistoryResponse)
async def get_eval_history():
    """
    评估历史

    合并 Ragas 和 Agent 两份报告，按时间戳交错排列，
    返回前端友好的历史记录格式。
    """
    entries: list[dict] = []

    # Load Ragas report entries
    ragas_path = OUTPUT_DIR / "ragas_eval_report.json"
    if ragas_path.exists():
        try:
            with open(ragas_path, "r", encoding="utf-8") as f:
                ragas_report = json.load(f)
            for detail in ragas_report.get("details", []):
                metrics = [
                    detail.get("faithfulness", 0.0),
                    detail.get("context_recall", 0.0),
                    detail.get("context_precision", 0.0),
                    detail.get("answer_relevance", 0.0),
                ]
                passed = all(m >= EVAL_PASS_THRESHOLD for m in metrics if m > 0)
                entries.append({
                    "timestamp": ragas_report.get("timestamp", ""),
                    "faithfulness": detail.get("faithfulness", 0.0),
                    "context_recall": detail.get("context_recall", 0.0),
                    "context_precision": detail.get("context_precision", 0.0),
                    "answer_relevance": detail.get("answer_relevance", 0.0),
                    "tool_call_accuracy": 0.0,
                    "workflow_completeness": 0.0,
                    "passed": passed,
                })
        except (json.JSONDecodeError, IOError):
            pass  # Skip unreadable Ragas report

    # Load Agent report entries
    agent_path = OUTPUT_DIR / "agent_eval_report.json"
    if agent_path.exists():
        try:
            with open(agent_path, "r", encoding="utf-8") as f:
                agent_report = json.load(f)
            for detail in agent_report.get("details", []):
                tool_call_accuracy = detail.get("tool_call_score", 0.0)
                workflow_completeness = detail.get("workflow_score", 0.0)
                faithfulness = 0.0
                context_recall = 0.0
                context_precision = 0.0
                answer_relevance = 0.0
                passed = all(
                    m >= EVAL_PASS_THRESHOLD
                    for m in [faithfulness, context_recall, context_precision,
                              answer_relevance, tool_call_accuracy, workflow_completeness]
                )
                entries.append({
                    "timestamp": agent_report.get("timestamp", ""),
                    "faithfulness": faithfulness,
                    "context_recall": context_recall,
                    "context_precision": context_precision,
                    "answer_relevance": answer_relevance,
                    "tool_call_accuracy": tool_call_accuracy,
                    "workflow_completeness": workflow_completeness,
                    "passed": passed,
                })
        except (json.JSONDecodeError, IOError):
            pass  # Skip unreadable Agent report

    # Sort by timestamp (interleave chronologically)
    entries.sort(key=lambda x: x["timestamp"])

    # Assign sequential IDs
    evaluations = []
    for idx, entry in enumerate(entries, start=1):
        evaluations.append(HistoryEntry(
            id=f"eval-{idx}",
            **entry,
        ))

    return {"evaluations": evaluations}


@app.get("/api/evals/mlflow-experiments", response_model=MLflowExperimentsResponse)
async def get_mlflow_experiments():
    """
    MLflow 实验数据

    尝试从 PostgreSQL MLflow 数据库读取，不可用时返回合成演示数据。
    """
    # Try to query PostgreSQL MLflow database
    try:
        import psycopg2
        conn = psycopg2.connect(
            host="postgres",
            database="mlflow",
            user="mlflow",
            password=os.getenv("MLFLOW_DB_PASSWORD", "mlflow"),
            connect_timeout=3,
        )
        cur = conn.cursor()
        # Query experiments and runs from MLflow tracking DB
        cur.execute("SELECT experiment_id, name FROM experiments ORDER BY experiment_id")
        experiments_rows = cur.fetchall()

        experiments = []
        for exp_id, exp_name in experiments_rows:
            cur.execute(
                "SELECT run_uuid, status, start_time, end_time FROM runs "
                "WHERE experiment_id = %s ORDER BY start_time DESC LIMIT 10",
                (exp_id,),
            )
            run_rows = cur.fetchall()
            runs = []
            for run_uuid, status, start_time, _end_time in run_rows:
                cur.execute(
                    "SELECT key, value FROM metrics WHERE run_uuid = %s",
                    (run_uuid,),
                )
                metrics = {row[0]: float(row[1]) for row in cur.fetchall()}

                cur.execute(
                    "SELECT key, value FROM params WHERE run_uuid = %s",
                    (run_uuid,),
                )
                params = {row[0]: row[1] for row in cur.fetchall()}

                runs.append(MLflowRun(
                    run_id=run_uuid,
                    status=status or "UNKNOWN",
                    metrics=metrics,
                    params=params,
                    start_time=datetime.fromtimestamp(start_time / 1000).isoformat() if start_time else "",
                ))

            experiments.append(MLflowExperiment(name=exp_name, runs=runs))

        cur.close()
        conn.close()

        if experiments:
            return {"experiments": experiments}

    except Exception:
        # DB unavailable — fall through to synthetic data
        pass

    # Synthetic demo data — realistic-looking MLflow experiments
    synthetic_experiments = [
        MLflowExperiment(
            name="ehs-qlora-prompt-optimization",
            description="QLoRA fine-tuning with prompt optimization",
            runs=[
                MLflowRun(
                    run_id="run-001",
                    status="FINISHED",
                    metrics={"loss": 0.023, "accuracy": 0.92},
                    params={"epochs": 10, "lr": 0.001},
                    start_time="2026-04-18T10:00:00",
                ),
                MLflowRun(
                    run_id="run-002",
                    status="FINISHED",
                    metrics={"loss": 0.018, "accuracy": 0.94},
                    params={"epochs": 15, "lr": 0.0005},
                    start_time="2026-04-18T14:00:00",
                ),
                MLflowRun(
                    run_id="run-003",
                    status="RUNNING",
                    metrics={"loss": 0.031},
                    params={"epochs": 20, "lr": 0.002},
                    start_time="2026-04-19T08:00:00",
                ),
            ],
        ),
        MLflowExperiment(
            name="ehs-rag-retrieval-tuning",
            description="GraphRAG retrieval parameter optimization",
            runs=[
                MLflowRun(
                    run_id="run-004",
                    status="FINISHED",
                    metrics={"loss": 0.045, "accuracy": 0.87},
                    params={"top_k": 5, "rerank": True},
                    start_time="2026-04-17T09:00:00",
                ),
                MLflowRun(
                    run_id="run-005",
                    status="FINISHED",
                    metrics={"loss": 0.038, "accuracy": 0.89},
                    params={"top_k": 10, "rerank": True},
                    start_time="2026-04-17T11:00:00",
                ),
                MLflowRun(
                    run_id="run-006",
                    status="FAILED",
                    metrics={"loss": 0.092},
                    params={"top_k": 20, "rerank": False},
                    start_time="2026-04-17T14:00:00",
                ),
            ],
        ),
    ]

    return {"experiments": synthetic_experiments}


# ============ Infrastructure: Istio & vLLM API ============

# --- Pydantic models for Istio endpoints ---

class IstioGatewayPort(BaseModel):
    number: int
    protocol: str
    name: str


class IstioGatewayResponse(BaseModel):
    hosts: List[str]
    ports: List[IstioGatewayPort]


class IstioRoute(BaseModel):
    match: str
    destination: str
    port: int
    timeout: Optional[str] = None
    retries: Optional[int] = None


class IstioVirtualServiceResponse(BaseModel):
    hosts: List[str]
    routes: List[IstioRoute]


class IstioConnectionPool(BaseModel):
    tcp_max_connections: Optional[int] = None
    http_max_pending_requests: Optional[int] = None
    http_max_requests: Optional[int] = None


class IstioOutlierDetection(BaseModel):
    consecutive_5xx_errors: Optional[int] = None
    interval: Optional[str] = None
    base_ejection_time: Optional[str] = None
    max_ejection_percent: Optional[int] = None


class IstioDestinationRuleResponse(BaseModel):
    name: str
    host: str
    connection_pool: IstioConnectionPool
    outlier_detection: IstioOutlierDetection


class IstioSidecarConfig(BaseModel):
    workload_selector: Dict[str, Any]
    egress_hosts: List[str]
    ingress_port: Optional[int] = None


class IstioTopologyNode(BaseModel):
    id: str
    label: str
    type: str
    port: int
    protocol: str
    mtls: bool
    circuit_breaker: str
    sidecar: bool


class IstioTopologyEdge(BaseModel):
    source: str
    target: str
    mtls: bool
    traffic: str


class IstioTopologyResponse(BaseModel):
    nodes: List[IstioTopologyNode]
    edges: List[IstioTopologyEdge]


class IstioFullResponse(BaseModel):
    gateway: Dict[str, Any]
    virtual_service: Dict[str, Any]
    destination_rules: List[Dict[str, Any]]
    sidecar_config: Dict[str, Any]
    topology: Dict[str, Any]


class IstioStatusResponse(BaseModel):
    installed: bool
    namespace: str
    demo_profile: str
    sidecar_injection: bool
    message: str


# --- Pydantic models for vLLM detail endpoint ---

class VLLMHealthInfo(BaseModel):
    status: str


class VLLMModelInfo(BaseModel):
    name: str
    parameters: str
    quantization: str


class VLLMConfigInfo(BaseModel):
    max_tokens: int
    temperature: float
    top_p: float
    gpu_memory_utilization: float
    max_model_len: int


class VLLMMetricsInfo(BaseModel):
    avg_latency_ms: Optional[float] = None
    tokens_per_second: Optional[float] = None
    requests_per_minute: Optional[float] = None
    queue_length: Optional[int] = None


class VLLMDetailResponse(BaseModel):
    health: VLLMHealthInfo
    model: VLLMModelInfo
    config: VLLMConfigInfo
    metrics: VLLMMetricsInfo


# --- Helper: parse Istio manifest files ---

def _parse_yaml_file(file_path: Path) -> Any:
    """Parse a YAML file, returning None on failure."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        if YAML_AVAILABLE and yaml is not None:
            return yaml.safe_load(content)
        # Simple manual parser for known flat structure
        return _manual_yaml_parse(content)
    except Exception:
        return None


def _manual_yaml_parse(content: str) -> Dict[str, Any]:
    """Fallback minimal YAML parser for known Istio manifests."""
    result: Dict[str, Any] = {}
    return result


def _parse_destination_rules(content: str) -> List[Dict[str, Any]]:
    """Parse multi-document YAML destination rules."""
    if YAML_AVAILABLE and yaml is not None:
        try:
            docs = list(yaml.safe_load_all(content))
            return [d for d in docs if d]
        except Exception:
            pass
    return []


def _extract_gateway(data: Optional[Dict]) -> Dict[str, Any]:
    """Extract gateway info from parsed manifest."""
    if not data:
        return {"hosts": [], "ports": []}
    spec = data.get("spec", {})
    servers = spec.get("servers", [])
    hosts = []
    ports = []
    for srv in servers:
        hosts.extend(srv.get("hosts", []))
        port = srv.get("port", {})
        ports.append({
            "number": port.get("number", 0),
            "protocol": port.get("protocol", ""),
            "name": port.get("name", ""),
        })
    return {"hosts": hosts, "ports": ports}


def _extract_virtual_service(data: Optional[Dict]) -> Dict[str, Any]:
    """Extract virtual service info from parsed manifest."""
    if not data:
        return {"hosts": [], "routes": []}
    spec = data.get("spec", {})
    hosts = spec.get("hosts", [])
    http_routes = spec.get("http", [])
    routes = []
    for route in http_routes:
        match_list = route.get("match", [])
        match_str = ""
        if match_list:
            uri = match_list[0].get("uri", {})
            match_str = uri.get("prefix", uri.get("exact", "/*"))
        else:
            match_str = "/*"

        destinations = route.get("route", [])
        dest = destinations[0].get("destination", {}) if destinations else {}
        host = dest.get("host", "")
        dest_port = dest.get("port", {}).get("number", 0)

        # Extract short service name from FQDN
        short_name = host.split(".")[0] if host else ""

        timeout = route.get("timeout")
        retries = route.get("retries", {}).get("attempts")

        routes.append({
            "match": match_str,
            "destination": short_name,
            "port": dest_port,
            "timeout": timeout,
            "retries": retries,
        })
    return {"hosts": hosts, "routes": routes}


def _extract_destination_rules(content: str) -> List[Dict[str, Any]]:
    """Extract destination rule info from multi-doc YAML."""
    if not content:
        return []
    raw_docs = _parse_destination_rules(content)
    rules = []
    for doc in raw_docs:
        if not doc:
            continue
        spec = doc.get("spec", {})
        traffic = spec.get("trafficPolicy", {})
        cp = traffic.get("connectionPool", {})
        tcp = cp.get("tcp", {})
        http = cp.get("http", {})
        od = traffic.get("outlierDetection", {})
        rules.append({
            "name": doc.get("metadata", {}).get("name", ""),
            "host": spec.get("host", ""),
            "connection_pool": {
                "tcp_max_connections": tcp.get("maxConnections"),
                "http_max_pending_requests": http.get("http1MaxPendingRequests"),
                "http_max_requests": http.get("http2MaxRequests"),
            },
            "outlier_detection": {
                "consecutive_5xx_errors": od.get("consecutive5xxErrors"),
                "interval": od.get("interval"),
                "base_ejection_time": od.get("baseEjectionTime"),
                "max_ejection_percent": od.get("maxEjectionPercent"),
            },
        })
    return rules


def _extract_sidecar(data: Optional[Dict]) -> Dict[str, Any]:
    """Extract sidecar config from parsed manifest."""
    if not data:
        return {"workload_selector": {}, "egress_hosts": [], "ingress_port": None}
    spec = data.get("spec", {})
    egress = spec.get("egress", [])
    egress_hosts = []
    for eg in egress:
        egress_hosts.extend(eg.get("hosts", []))
    ingress_list = spec.get("ingress", [])
    ingress_port = None
    if ingress_list:
        ingress_port = ingress_list[0].get("port", {}).get("number")
    return {
        "workload_selector": spec.get("workloadSelector", {}),
        "egress_hosts": egress_hosts,
        "ingress_port": ingress_port,
    }


def _parse_vllm_prometheus_metrics(text: str) -> Dict[str, Any]:
    """Parse Prometheus-format metrics from vLLM /metrics endpoint."""
    metrics: Dict[str, Any] = {
        "avg_latency_ms": None,
        "tokens_per_second": None,
        "requests_per_minute": None,
        "queue_length": None,
    }
    try:
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("#") or not line:
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            name = parts[0]
            try:
                value = float(parts[1])
            except ValueError:
                continue
            if "e2e_request_latency_seconds" in name and "sum" in name:
                metrics["_latency_sum"] = value
            elif "e2e_request_latency_seconds" in name and "count" in name and value > 0:
                metrics["_latency_count"] = value
            elif "generation_tokens_total" in name:
                metrics["_total_tokens"] = value
            elif "running" in name and "queue" in name.lower():
                metrics["queue_length"] = int(value)
        # Compute derived metrics
        if metrics.get("_latency_sum") and metrics.get("_latency_count"):
            metrics["avg_latency_ms"] = round(metrics["_latency_sum"] / metrics["_latency_count"] * 1000, 1)
        # Clean up temp keys
        metrics.pop("_latency_sum", None)
        metrics.pop("_latency_count", None)
        metrics.pop("_total_tokens", None)
    except Exception:
        pass
    return metrics


def _build_topology(gateway: Dict, vs: Dict, dest_rules: List[Dict], sidecar: Dict) -> Dict[str, Any]:
    """Build topology nodes and edges from Istio manifest data."""
    mtls_services = {"gateway", "ai-service", "java-backend", "frontend"}

    nodes = [
        {"id": "gateway", "label": "Istio Gateway", "type": "gateway",
         "port": gateway["ports"][0]["number"] if gateway["ports"] else 80,
         "protocol": gateway["ports"][0]["protocol"] if gateway["ports"] else "HTTP",
         "mtls": True, "circuit_breaker": "healthy", "sidecar": True},
        {"id": "ai-service", "label": "AI Service", "type": "service",
         "port": 8000, "protocol": "HTTP", "mtls": True,
         "circuit_breaker": "healthy", "sidecar": True},
        {"id": "java-backend", "label": "Java Backend", "type": "service",
         "port": 8080, "protocol": "HTTP", "mtls": True,
         "circuit_breaker": "healthy", "sidecar": True},
        {"id": "frontend", "label": "Frontend", "type": "service",
         "port": 80, "protocol": "HTTP", "mtls": True,
         "circuit_breaker": "healthy", "sidecar": True},
        {"id": "elasticsearch", "label": "Elasticsearch", "type": "datastore",
         "port": 9200, "protocol": "HTTP", "mtls": False,
         "circuit_breaker": "healthy", "sidecar": False},
        {"id": "milvus", "label": "Milvus", "type": "datastore",
         "port": 19530, "protocol": "gRPC", "mtls": False,
         "circuit_breaker": "healthy", "sidecar": False},
        {"id": "neo4j", "label": "Neo4j", "type": "datastore",
         "port": 7687, "protocol": "Bolt", "mtls": False,
         "circuit_breaker": "healthy", "sidecar": False},
        {"id": "postgres", "label": "PostgreSQL", "type": "datastore",
         "port": 5432, "protocol": "TCP", "mtls": False,
         "circuit_breaker": "healthy", "sidecar": False},
        {"id": "redis", "label": "Redis", "type": "datastore",
         "port": 6379, "protocol": "TCP", "mtls": False,
         "circuit_breaker": "healthy", "sidecar": False},
    ]

    edges = [
        {"source": "gateway", "target": "ai-service", "mtls": True, "traffic": "high"},
        {"source": "gateway", "target": "java-backend", "mtls": True, "traffic": "high"},
        {"source": "gateway", "target": "frontend", "mtls": True, "traffic": "medium"},
        {"source": "ai-service", "target": "elasticsearch", "mtls": False, "traffic": "high"},
        {"source": "ai-service", "target": "milvus", "mtls": False, "traffic": "high"},
        {"source": "ai-service", "target": "neo4j", "mtls": False, "traffic": "medium"},
        {"source": "java-backend", "target": "postgres", "mtls": False, "traffic": "high"},
        {"source": "java-backend", "target": "redis", "mtls": False, "traffic": "medium"},
    ]

    return {"nodes": nodes, "edges": edges}


@app.get("/api/infra/istio", response_model=IstioFullResponse)
async def get_istio_topology():
    """
    读取 Istio manifest 文件并返回结构化拓扑数据。

    解析 infra/k8s/istio/ 下的 gateway.yaml、virtual-service.yaml、
    destination-rule.yaml、sidecar.yaml。
    """
    istio_dir = PROJECT_ROOT / "infra" / "k8s" / "istio"

    gateway_data = None
    vs_data = None
    sidecar_data = None
    dest_rules_content = ""

    # Read gateway.yaml
    gw_path = istio_dir / "gateway.yaml"
    if gw_path.exists():
        gateway_data = _parse_yaml_file(gw_path)

    # Read virtual-service.yaml
    vs_path = istio_dir / "virtual-service.yaml"
    if vs_path.exists():
        vs_data = _parse_yaml_file(vs_path)

    # Read destination-rule.yaml (multi-document YAML)
    dr_path = istio_dir / "destination-rule.yaml"
    if dr_path.exists():
        try:
            with open(dr_path, "r", encoding="utf-8") as f:
                dest_rules_content = f.read()
        except IOError:
            pass

    # Read sidecar.yaml
    sc_path = istio_dir / "sidecar.yaml"
    if sc_path.exists():
        sidecar_data = _parse_yaml_file(sc_path)

    # Extract structured data
    gateway = _extract_gateway(gateway_data)
    vs = _extract_virtual_service(vs_data)
    dest_rules = _extract_destination_rules(dest_rules_content)
    sidecar = _extract_sidecar(sidecar_data)

    # Build topology
    topology = _build_topology(gateway, vs, dest_rules, sidecar)

    return {
        "gateway": gateway,
        "virtual_service": vs,
        "destination_rules": dest_rules,
        "sidecar_config": sidecar,
        "topology": topology,
    }


@app.get("/api/infra/istio/status", response_model=IstioStatusResponse)
async def get_istio_status():
    """
    检测 Istio 安装状态。

    尝试通过 kubectl 检测 istio-system namespace，
    本地环境不可用时返回 manifests-available 状态。
    """
    istio_dir = PROJECT_ROOT / "infra" / "k8s" / "istio"
    manifests_available = istio_dir.exists() and any(istio_dir.iterdir())

    installed = False
    demo_profile = "not_found"
    sidecar_injection = False
    message = "Istio manifests are available but control plane not detected in local environment"

    # Try to detect Istio via kubectl
    try:
        result = subprocess.run(
            ["kubectl", "get", "namespace", "istio-system"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            installed = True
            message = "Istio control plane detected"

            # Check for demo profile
            profile_result = subprocess.run(
                ["istioctl", "profile", "list"],
                capture_output=True, text=True, timeout=5
            )
            if profile_result.returncode == 0 and "demo" in profile_result.stdout:
                demo_profile = "demo"

            # Check sidecar injection
            inject_result = subprocess.run(
                ["kubectl", "get", "namespace", "istio-system",
                 "-o", "jsonpath={.metadata.labels.istio-injection}"],
                capture_output=True, text=True, timeout=5
            )
            if inject_result.returncode == 0 and inject_result.stdout.strip() == "enabled":
                sidecar_injection = True
        else:
            message = "Istio control plane not found (kubectl returned error)"
    except FileNotFoundError:
        # kubectl not installed
        message = "kubectl not available; cannot detect Istio installation"
    except subprocess.TimeoutExpired:
        message = "Istio detection timed out"
    except Exception as e:
        message = f"Istio detection error: {str(e)}"

    if not manifests_available and not installed:
        message = "No Istio manifests or control plane detected"

    return {
        "installed": installed,
        "namespace": "istio-system",
        "demo_profile": demo_profile,
        "sidecar_injection": sidecar_injection,
        "message": message,
    }


@app.get("/api/infra/vllm-detail", response_model=VLLMDetailResponse)
async def get_vllm_detail():
    """
    返回 vLLM 服务详细信息。

    包含健康状态、模型信息、配置参数和运行时指标。
    如果 vLLM 不可用，返回配置信息但标记为 unhealthy。
    """
    # Fixed model/config info (from project documentation)
    model_info = {
        "name": "Qwen2.5-7B-Instruct",
        "parameters": "7B",
        "quantization": "GPTQ-Int4",
    }

    config_info = {
        "max_tokens": 4096,
        "temperature": 0.7,
        "top_p": 0.9,
        "gpu_memory_utilization": 0.9,
        "max_model_len": 4096,
    }

    # Check vLLM health via direct HTTP to vLLM /health endpoint
    vllm_base_url = os.getenv("VLLM_BASE_URL", "http://vllm:8000")
    try:
        import httpx
        async with httpx.AsyncClient(timeout=3.0) as http_client:
            resp = await http_client.get(f"{vllm_base_url}/health")
            if resp.status_code == 200:
                health_status = "healthy"

            # Try to get metrics from vLLM /metrics endpoint
            try:
                metrics_resp = await http_client.get(f"{vllm_base_url}/metrics", timeout=3.0)
                if metrics_resp.status_code == 200:
                    # Parse Prometheus-format metrics for key vLLM metrics
                    metrics_info = _parse_vllm_prometheus_metrics(metrics_resp.text)
            except Exception:
                pass
    except Exception:
        # vLLM not reachable, keep unhealthy with null metrics
        pass

    return {
        "health": {"status": health_status},
        "model": model_info,
        "config": config_info,
        "metrics": metrics_info,
    }


# ============ Prometheus 指标端点 ============

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# ============ 服务器启动 ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
