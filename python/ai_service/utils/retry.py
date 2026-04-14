"""
重试工具
指数退避策略：delay = base * (2 ** attempt)
"""
import asyncio
import logging
from typing import Callable, Any, Optional, TypeVar, Union
from functools import wraps

logger = logging.getLogger(__name__)

F = TypeVar('F', bound=Callable[..., Any])


def retry_with_backoff(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exceptions: tuple = (Exception,),
    retry_on: Optional[Callable[[Exception], bool]] = None
) -> Callable[[F], F]:
    """
    重试装饰器 - 指数退避

    Args:
        max_attempts: 最大重试次数
        base_delay: 基础延迟（秒）
        max_delay: 最大延迟（秒）
        exceptions: 触发重试的异常类型
        retry_on: 可选的自定义重试条件函数

    Returns:
        装饰器函数

    Example:
        @retry_with_backoff(max_attempts=3, exceptions=(ConnectionError, TimeoutError))
        async def search(self, query: str, top_k: int) -> list[Document]:
            ...
    """
    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            last_exception = None

            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    # 检查自定义重试条件
                    if retry_on and not retry_on(e):
                        raise

                    last_exception = e

                    if attempt < max_attempts - 1:
                        delay = min(base_delay * (2 ** attempt), max_delay)
                        logger.warning(
                            f"{func.__name__} failed (attempt {attempt + 1}/{max_attempts}): {e}. "
                            f"Retrying in {delay:.1f}s"
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(f"{func.__name__} failed after {max_attempts} attempts: {e}")

            raise last_exception

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            last_exception = None

            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    # 检查自定义重试条件
                    if retry_on and not retry_on(e):
                        raise

                    last_exception = e

                    if attempt < max_attempts - 1:
                        delay = min(base_delay * (2 ** attempt), max_delay)
                        logger.warning(
                            f"{func.__name__} failed (attempt {attempt + 1}/{max_attempts}): {e}. "
                            f"Retrying in {delay:.1f}s"
                        )
                        asyncio.get_event_loop().run_until_complete(asyncio.sleep(delay))
                    else:
                        logger.error(f"{func.__name__} failed after {max_attempts} attempts: {e}")

            raise last_exception

        # 根据原函数是否为异步函数返回对应的包装器
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        else:
            return sync_wrapper  # type: ignore

    return decorator  # type: ignore


def retry_async(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exceptions: tuple = (Exception,)
):
    """
    异步重试装饰器（简化版本）

    Example:
        @retry_async(max_attempts=3, exceptions=(ConnectionError,))
        async def fetch_data(url: str) -> dict:
            ...
    """
    return retry_with_backoff(
        max_attempts=max_attempts,
        base_delay=base_delay,
        max_delay=max_delay,
        exceptions=exceptions
    )
