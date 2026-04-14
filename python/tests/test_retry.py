"""
重试工具测试
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, patch

from ai_service.utils.retry import retry_with_backoff, retry_async


class TestRetryWithBackoff:
    """重试装饰器测试"""

    @pytest.mark.asyncio
    async def test_successful_execution(self):
        """测试成功执行（不需要重试）"""

        call_count = 0

        @retry_with_backoff(max_attempts=3)
        async def success_func():
            nonlocal call_count
            call_count += 1
            return "success"

        result = await success_func()
        assert result == "success"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_on_failure(self):
        """测试失败后重试"""

        call_count = 0

        @retry_with_backoff(max_attempts=3, base_delay=0.01)
        async def fail_then_success():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Connection failed")
            return "success"

        result = await fail_then_success()
        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_max_attempts_exceeded(self):
        """测试超过最大重试次数"""

        call_count = 0

        @retry_with_backoff(max_attempts=3, base_delay=0.01)
        async def always_fail():
            nonlocal call_count
            call_count += 1
            raise ConnectionError("Connection failed")

        with pytest.raises(ConnectionError):
            await always_fail()

        assert call_count == 3

    @pytest.mark.asyncio
    async def test_specific_exception_handling(self):
        """测试特定异常处理"""

        call_count = 0

        @retry_with_backoff(max_attempts=3, base_delay=0.01, exceptions=(ConnectionError,))
        async def raise_different_exception():
            nonlocal call_count
            call_count += 1
            raise ValueError("Value error")

        # ValueError 不在 exceptions 列表中，应该立即抛出
        with pytest.raises(ValueError):
            await raise_different_exception()

        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_on_condition(self):
        """测试基于条件的重试"""

        call_count = 0

        def should_retry(e):
            return isinstance(e, ConnectionError)

        @retry_with_backoff(
            max_attempts=3,
            base_delay=0.01,
            exceptions=(Exception,),
            retry_on=should_retry
        )
        async def fail_with_different_errors():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ValueError("Should not retry")
            return "success"

        # 第一次抛出 ValueError，不重试
        with pytest.raises(ValueError):
            await fail_with_different_errors()

        assert call_count == 1

    @pytest.mark.asyncio
    async def test_exponential_backoff(self):
        """测试指数退避"""
        import time

        call_times = []
        call_count = 0

        @retry_with_backoff(max_attempts=4, base_delay=0.1, max_delay=1.0)
        async def track_timing():
            nonlocal call_count
            call_count += 1
            call_times.append(time.time())
            if call_count < 4:
                raise ConnectionError("Failed")
            return "success"

        start_time = time.time()
        result = await track_timing()

        assert result == "success"
        assert len(call_times) == 4

        # 验证延迟大致符合指数退避
        # 第一次重试：~0.1s, 第二次：~0.2s, 第三次：~0.4s
        delays = [call_times[i] - call_times[i - 1] for i in range(1, len(call_times))]

        # 允许一定误差
        assert delays[0] >= 0.08  # 第一次延迟至少 80ms
        assert delays[1] >= 0.15  # 第二次延迟至少 150ms
        assert delays[2] >= 0.30  # 第三次延迟至少 300ms

    @pytest.mark.asyncio
    async def test_max_delay_cap(self):
        """测试最大延迟上限"""

        call_count = 0
        call_times = []

        @retry_with_backoff(max_attempts=4, base_delay=10.0, max_delay=0.1)
        async def fail_with_max_cap():
            nonlocal call_count
            call_count += 1
            call_times.append(asyncio.get_event_loop().time())
            if call_count < 4:
                raise ConnectionError("Failed")
            return "success"

        result = await fail_with_max_cap()

        assert result == "success"
        assert len(call_times) == 4

        # 验证每次延迟不超过最大延迟
        delays = [call_times[i] - call_times[i - 1] for i in range(1, len(call_times))]
        for delay in delays:
            assert delay <= 0.15  # 允许少量误差


class TestRetryAsync:
    """异步重试装饰器测试"""

    @pytest.mark.asyncio
    async def test_retry_async_basic(self):
        """测试基本异步重试"""

        call_count = 0

        @retry_async(max_attempts=3, base_delay=0.01)
        async def api_call():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise TimeoutError("Timeout")
            return {"data": "result"}

        result = await api_call()
        assert result == {"data": "result"}
        assert call_count == 2


class TestSyncRetry:
    """同步函数重试测试"""

    def test_sync_function_retry(self):
        """测试同步函数重试"""

        call_count = 0

        @retry_with_backoff(max_attempts=3, base_delay=0.01)
        def sync_fail_then_success():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Failed")
            return "success"

        result = sync_fail_then_success()
        assert result == "success"
        assert call_count == 3
