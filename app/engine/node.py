"""
Node abstraction for graph execution.
"""

import asyncio
import inspect
from typing import Any, Callable

from app.constants import STATE_KEY_DELAY, STATE_KEY_STOP


class Node:
    """
    Wrapper for node functions that supports both sync and async handlers.

    Nodes receive state and tools, and return updated state.
    """

    def __init__(
        self,
        name: str,
        handler: Callable[[dict[str, Any], Any], dict[str, Any] | Any],
        timeout_seconds: float | None = None,
        retries: int = 0,
        retry_backoff_seconds: float = 1.0,
    ):
        """
        Initialize node.

        Args:
            name: Node name
            handler: Node function (sync or async)
            timeout_seconds: Optional timeout for node execution
            retries: Number of retries on failure
            retry_backoff_seconds: Seconds to wait between retries
        """
        self.name = name
        self.handler = handler
        self.timeout_seconds = timeout_seconds
        self.retries = retries
        self.retry_backoff_seconds = retry_backoff_seconds
        self._is_async = inspect.iscoroutinefunction(handler)

    async def execute(
        self, state: dict[str, Any], tools: Any
    ) -> dict[str, Any]:
        """
        Execute node with state and tools.

        Args:
            state: Current state dictionary
            tools: ToolRegistry instance

        Returns:
            Updated state dictionary

        Raises:
            Exception: If node execution fails after retries
        """
        last_exception = None

        for attempt in range(self.retries + 1):
            try:
                if self.timeout_seconds:
                    result = await asyncio.wait_for(
                        self._execute_once(state, tools),
                        timeout=self.timeout_seconds,
                    )
                else:
                    result = await self._execute_once(state, tools)

                # Handle special state markers
                if isinstance(result, dict):
                    # Handle delay
                    if STATE_KEY_DELAY in result:
                        delay = result.pop(STATE_KEY_DELAY)
                        if isinstance(delay, (int, float)) and delay > 0:
                            await asyncio.sleep(delay)

                    # Handle stop
                    if result.get(STATE_KEY_STOP):
                        result[STATE_KEY_STOP] = True

                return result

            except asyncio.TimeoutError as e:
                last_exception = e
                if attempt < self.retries:
                    await asyncio.sleep(self.retry_backoff_seconds * (attempt + 1))
                else:
                    raise

            except Exception as e:
                last_exception = e
                if attempt < self.retries:
                    await asyncio.sleep(self.retry_backoff_seconds * (attempt + 1))
                else:
                    raise

        # Should not reach here, but just in case
        if last_exception:
            raise last_exception

        return state

    async def _execute_once(
        self, state: dict[str, Any], tools: Any
    ) -> dict[str, Any]:
        """Execute node once (sync or async)."""
        if self._is_async:
            result = await self.handler(state, tools)
        else:
            # Run sync function in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, self.handler, state, tools)

        # Ensure result is a dict
        if not isinstance(result, dict):
            return {"result": result}

        return result

