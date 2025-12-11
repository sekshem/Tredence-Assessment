"""
Tool Registry for managing callable tools.

Assignment requirement: Tool Registry that nodes can call.
"""

import asyncio
import inspect
from typing import Any, Callable


class ToolRegistry:
    """
    Registry for tools that can be called from nodes.

    Tools can be synchronous or asynchronous functions.
    """

    def __init__(self):
        """Initialize empty tool registry."""
        self._tools: dict[str, Callable] = {}

    def register(self, name: str, func: Callable) -> None:
        """
        Register a tool function.

        Args:
            name: Tool name
            func: Tool function (sync or async)
        """
        self._tools[name] = func

    def get(self, name: str) -> Callable | None:
        """
        Get a tool by name.

        Args:
            name: Tool name

        Returns:
            Tool function or None if not found
        """
        return self._tools.get(name)

    async def call(self, name: str, *args: Any, **kwargs: Any) -> Any:
        """
        Call a tool by name.

        Args:
            name: Tool name
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Tool result

        Raises:
            KeyError: If tool not found
        """
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Tool '{name}' not found")

        if inspect.iscoroutinefunction(tool):
            return await tool(*args, **kwargs)
        else:
            # Run sync function in thread pool
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, lambda: tool(*args, **kwargs))

    def __getitem__(self, name: str) -> Callable:
        """Get tool using dictionary syntax."""
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Tool '{name}' not found")
        return tool

    def __contains__(self, name: str) -> bool:
        """Check if tool exists."""
        return name in self._tools

    def keys(self) -> list[str]:
        """Get all tool names."""
        return list(self._tools.keys())

