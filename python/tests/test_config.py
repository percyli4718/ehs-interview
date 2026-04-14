"""
配置模块测试
"""
import os
import sys
import pytest
from unittest.mock import patch
from importlib import reload


class TestESConfig:
    """Elasticsearch 配置测试"""

    def test_default_values(self):
        """测试默认配置值"""
        # 确保没有环境变量
        with patch.dict(os.environ, {}, clear=True):
            # 重新导入以获取干净的状态
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import ESConfig

            config = ESConfig()
            assert config.url == "http://localhost:9200"
            assert config.index == "ehs_documents"
            assert config.timeout == 30

    def test_env_override(self):
        """测试环境变量覆盖"""
        with patch.dict(os.environ, {
            "ES_URL": "http://es.example.com:9200",
            "ES_INDEX": "test_index",
            "ES_TIMEOUT": "60"
        }):
            # 重新导入以获取新的环境变量
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import ESConfig

            config = ESConfig()
            assert config.url == "http://es.example.com:9200"
            assert config.index == "test_index"
            assert config.timeout == 60


class TestMilvusConfig:
    """Milvus 配置测试"""

    def test_default_values(self):
        """测试默认配置值"""
        with patch.dict(os.environ, {}, clear=True):
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import MilvusConfig

            config = MilvusConfig()
            assert config.uri == "http://localhost:19530"
            assert config.collection == "ehs_vectors"
            assert config.timeout == 30

    def test_env_override(self):
        """测试环境变量覆盖"""
        with patch.dict(os.environ, {
            "MILVUS_URI": "http://milvus.example.com:19530",
            "MILVUS_COLLECTION": "test_collection",
            "MILVUS_TIMEOUT": "45"
        }):
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import MilvusConfig

            config = MilvusConfig()
            assert config.uri == "http://milvus.example.com:19530"
            assert config.collection == "test_collection"
            assert config.timeout == 45


class TestNeo4jConfig:
    """Neo4j 配置测试"""

    def test_default_values(self):
        """测试默认配置值"""
        with patch.dict(os.environ, {}, clear=True):
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import Neo4jConfig

            config = Neo4jConfig()
            assert config.uri == "bolt://localhost:7687"
            assert config.user == "neo4j"
            assert config.password == "ehs123456"
            assert config.database == "neo4j"

    def test_env_override(self):
        """测试环境变量覆盖"""
        with patch.dict(os.environ, {
            "NEO4J_URI": "bolt://neo4j.example.com:7687",
            "NEO4J_USER": "admin",
            "NEO4J_PASSWORD": "secret_password",
            "NEO4J_DATABASE": "graph_db"
        }):
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import Neo4jConfig

            config = Neo4jConfig()
            assert config.uri == "bolt://neo4j.example.com:7687"
            assert config.user == "admin"
            assert config.password == "secret_password"
            assert config.database == "graph_db"


class TestRagasConfig:
    """Ragas 配置测试"""

    def test_default_values(self):
        """测试默认配置值"""
        with patch.dict(os.environ, {}, clear=True):
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import RagasConfig

            config = RagasConfig()
            assert config.pass_threshold == 0.7
            assert config.max_context_length == 5

    def test_env_override(self):
        """测试环境变量覆盖"""
        with patch.dict(os.environ, {
            "RAGAS_PASS_THRESHOLD": "0.85",
            "RAGAS_MAX_CONTEXT": "10"
        }):
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import RagasConfig

            config = RagasConfig()
            assert config.pass_threshold == 0.85
            assert config.max_context_length == 10


class TestServerConfig:
    """服务器配置测试"""

    def test_default_values(self):
        """测试默认配置值"""
        with patch.dict(os.environ, {}, clear=True):
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import ServerConfig

            config = ServerConfig()
            assert config.host == "0.0.0.0"
            assert config.port == 8000
            assert config.debug is False
            assert config.version == "0.1.0"

    def test_env_override(self):
        """测试环境变量覆盖"""
        with patch.dict(os.environ, {
            "SERVER_HOST": "127.0.0.1",
            "SERVER_PORT": "9000",
            "SERVER_DEBUG": "true"
        }):
            if 'ai_service.config' in sys.modules:
                del sys.modules['ai_service.config']
            from ai_service.config import ServerConfig

            config = ServerConfig()
            assert config.host == "127.0.0.1"
            assert config.port == 9000
            assert config.debug is True
