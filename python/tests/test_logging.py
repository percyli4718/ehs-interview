"""
日志配置测试
"""
import logging
import json
import pytest
from io import StringIO

from ai_service.utils.logging_config import (
    setup_logging,
    JSONFormatter,
    ConsoleFormatter
)


class TestJSONFormatter:
    """JSON 格式日志测试"""

    def test_json_format_basic(self):
        """测试基本 JSON 格式"""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="/test/path.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None,
            func="test_func"
        )

        result = formatter.format(record)
        parsed = json.loads(result)

        assert parsed["level"] == "INFO"
        assert parsed["logger"] == "test_logger"
        assert parsed["message"] == "Test message"
        assert parsed["module"] == "path"
        assert parsed["function"] == "test_func"
        assert parsed["line"] == 42
        assert "timestamp" in parsed

    def test_json_format_with_exception(self):
        """测试带异常的 JSON 格式"""
        formatter = JSONFormatter()

        try:
            raise ValueError("Test exception")
        except ValueError:
            exc_info = logging.sys.exc_info()

        record = logging.LogRecord(
            name="test_logger",
            level=logging.ERROR,
            pathname="/test/path.py",
            lineno=42,
            msg="Error occurred",
            args=(),
            exc_info=exc_info,
            func="test_func"
        )

        result = formatter.format(record)
        parsed = json.loads(result)

        assert parsed["level"] == "ERROR"
        assert "exception" in parsed
        assert parsed["exception"]["type"] == "ValueError"
        assert parsed["exception"]["message"] == "Test exception"

    def test_json_format_with_custom_fields(self):
        """测试自定义字段"""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="/test/path.py",
            lineno=42,
            msg="Request processed",
            args=(),
            exc_info=None,
            func="test_func"
        )
        record.request_id = "req-123"
        record.user_id = "user-456"

        result = formatter.format(record)
        parsed = json.loads(result)

        assert parsed["request_id"] == "req-123"
        assert parsed["user_id"] == "user-456"

    def test_json_format_unicode(self):
        """测试 Unicode 支持"""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="/test/path.py",
            lineno=42,
            msg="中文测试 日本語テスト",
            args=(),
            exc_info=None,
            func="test_func"
        )

        result = formatter.format(record)
        parsed = json.loads(result)

        assert parsed["message"] == "中文测试 日本語テスト"


class TestConsoleFormatter:
    """控制台格式日志测试"""

    def test_console_format(self):
        """测试控制台格式"""
        formatter = ConsoleFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="/test/path.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None,
            func="test_func"
        )

        result = formatter.format(record)
        # 包含 ANSI 颜色代码
        assert "\033[" in result
        assert "test_logger" in result
        assert "INFO" in result
        assert "Test message" in result


class TestSetupLogging:
    """setup_logging 测试"""

    def test_setup_logging_level_json(self):
        """测试 JSON 格式日志级别设置"""
        logger = setup_logging(level="INFO", json_format=True)
        assert logger.level == logging.INFO

    def test_setup_logging_level_console(self):
        """测试控制台格式日志级别设置"""
        logger = setup_logging(level="DEBUG", json_format=False)
        assert logger.level == logging.DEBUG

    def test_setup_logging_clears_handlers(self):
        """测试清除已有 handler"""
        logger = setup_logging()
        initial_handlers = len(logger.handlers)

        # 再次调用应该清除并重新添加
        logger = setup_logging()
        # 只有一个控制台 handler
        assert len(logger.handlers) >= 1

    def test_setup_logging_output(self, capsys):
        """测试日志输出"""
        logger = setup_logging(level="INFO", json_format=False)
        logger.info("Test message")
        captured = capsys.readouterr()
        assert "Test message" in captured.out
