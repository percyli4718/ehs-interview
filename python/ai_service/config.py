"""
配置管理
从环境变量读取配置，支持不同部署环境

注意：配置类使用 __post_init__ 来延迟读取环境变量，
这样可以在实例化时（而非类定义时）读取最新的环境变量值。
"""
import os
from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path

# 加载 .env 文件（确保在模块导入时环境变量已就绪）
_env_path = Path(__file__).parent.parent / ".env"
if _env_path.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(_env_path)
    except ImportError:
        pass


@dataclass
class ESConfig:
    """Elasticsearch 配置"""
    _url: str = field(default="", init=False)
    _index: str = field(default="", init=False)
    _timeout: int = field(default=0, init=False)

    def __post_init__(self):
        self._url = os.getenv("ES_URL", "http://elasticsearch:9200")
        self._index = os.getenv("ES_INDEX", "ehs_documents")
        self._timeout = int(os.getenv("ES_TIMEOUT", "30"))

    @property
    def url(self) -> str:
        return self._url

    @property
    def index(self) -> str:
        return self._index

    @property
    def timeout(self) -> int:
        return self._timeout


@dataclass
class MilvusConfig:
    """Milvus 向量数据库配置"""
    _uri: str = field(default="", init=False)
    _collection: str = field(default="", init=False)
    _timeout: int = field(default=0, init=False)

    def __post_init__(self):
        self._uri = os.getenv("MILVUS_URI", "http://milvus:19530")
        self._collection = os.getenv("MILVUS_COLLECTION", "ehs_vectors")
        self._timeout = int(os.getenv("MILVUS_TIMEOUT", "30"))

    @property
    def uri(self) -> str:
        return self._uri

    @property
    def collection(self) -> str:
        return self._collection

    @property
    def timeout(self) -> int:
        return self._timeout


@dataclass
class Neo4jConfig:
    """Neo4j 图数据库配置"""
    _uri: str = field(default="", init=False)
    _user: str = field(default="", init=False)
    _password: str = field(default="", init=False)
    _database: str = field(default="", init=False)

    def __post_init__(self):
        self._uri = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
        self._user = os.getenv("NEO4J_USER", "neo4j")
        self._password = os.getenv("NEO4J_PASSWORD", "ehs123456")
        self._database = os.getenv("NEO4J_DATABASE", "neo4j")

    @property
    def uri(self) -> str:
        return self._uri

    @property
    def user(self) -> str:
        return self._user

    @property
    def password(self) -> str:
        return self._password

    @property
    def database(self) -> str:
        return self._database


@dataclass
class RagasConfig:
    """Ragas 评估配置"""
    _pass_threshold: float = field(default=0.0, init=False)
    _max_context_length: int = field(default=0, init=False)

    def __post_init__(self):
        self._pass_threshold = float(os.getenv("RAGAS_PASS_THRESHOLD", "0.7"))
        self._max_context_length = int(os.getenv("RAGAS_MAX_CONTEXT", "5"))

    @property
    def pass_threshold(self) -> float:
        return self._pass_threshold

    @property
    def max_context_length(self) -> int:
        return self._max_context_length


@dataclass
class ServerConfig:
    """服务器配置"""
    _host: str = field(default="", init=False)
    _port: int = field(default=0, init=False)
    _debug: bool = field(default=False, init=False)
    version: str = "0.1.0"

    def __post_init__(self):
        self._host = os.getenv("SERVER_HOST", "0.0.0.0")
        self._port = int(os.getenv("SERVER_PORT", "8000"))
        self._debug = os.getenv("SERVER_DEBUG", "false").lower() == "true"

    @property
    def host(self) -> str:
        return self._host

    @property
    def port(self) -> int:
        return self._port

    @property
    def debug(self) -> bool:
        return self._debug


# 单例配置实例
def get_es_config() -> ESConfig:
    """获取 ES 配置实例"""
    return ESConfig()


def get_milvus_config() -> MilvusConfig:
    """获取 Milvus 配置实例"""
    return MilvusConfig()


def get_neo4j_config() -> Neo4jConfig:
    """获取 Neo4j 配置实例"""
    return Neo4jConfig()


def get_ragas_config() -> RagasConfig:
    """获取 Ragas 配置实例"""
    return RagasConfig()


def get_server_config() -> ServerConfig:
    """获取服务器配置实例"""
    return ServerConfig()


@dataclass
class LangFuseConfig:
    """LangFuse LLMOps 追踪配置"""
    _url: str = field(default="", init=False)
    _public_key: str = field(default="", init=False)
    _secret_key: str = field(default="", init=False)
    _enabled: bool = field(default=False, init=False)

    def __post_init__(self):
        self._url = os.getenv("LANGFUSE_URL", "http://localhost:3001")
        self._public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "")
        self._secret_key = os.getenv("LANGFUSE_SECRET_KEY", "")
        self._enabled = os.getenv("LANGFUSE_ENABLED", "false").lower() == "true"

    @property
    def url(self) -> str:
        return self._url

    @property
    def public_key(self) -> str:
        return self._public_key

    @property
    def secret_key(self) -> str:
        return self._secret_key

    @property
    def enabled(self) -> bool:
        return self._enabled


def get_langfuse_config() -> LangFuseConfig:
    """获取 LangFuse 配置实例"""
    return LangFuseConfig()


langfuse_config = get_langfuse_config()


# 全局单例（模块加载时创建）
es_config = get_es_config()
milvus_config = get_milvus_config()
neo4j_config = get_neo4j_config()
ragas_config = get_ragas_config()
server_config = get_server_config()
