"""
FastAPI application entry point.

Assignment requirement: App runs with uvicorn app.main:app --reload
"""

import asyncio
import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routers import router
from app.config import settings
from app.engine.graph import GraphRunner
from app.storage import MemoryStorage, SQLiteStorage
from app.tools.registry import ToolRegistry

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Global instances (will be initialized in lifespan)
storage_instance: MemoryStorage | SQLiteStorage | None = None
runner_instance: GraphRunner | None = None


def create_tool_registry() -> ToolRegistry:
    """Create and register all tools."""
    from app.tools.code_analysis import (
        calculate_quality_score,
        count_functions,
        detect_smells_simple,
        measure_complexity_simple,
        suggest_improvements_simple,
    )

    registry = ToolRegistry()
    registry.register("count_functions", count_functions)
    registry.register("measure_complexity_simple", measure_complexity_simple)
    registry.register("detect_smells_simple", detect_smells_simple)
    registry.register("suggest_improvements_simple", suggest_improvements_simple)
    registry.register("calculate_quality_score", calculate_quality_score)

    return registry


def create_storage() -> MemoryStorage | SQLiteStorage:
    """Create storage instance based on config."""
    if settings.graph_store == "sqlite":
        logger.info(f"Using SQLite storage: {settings.sqlite_url}")
        return SQLiteStorage(settings.sqlite_url)
    else:
        logger.info("Using in-memory storage")
        return MemoryStorage()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown.

    Assignment requirement: Graceful shutdown and cleanup.
    """
    global storage_instance, runner_instance

    # Startup
    logger.info("=" * 60)
    logger.info("Tredence Workflow Engine")
    logger.info(f"Storage: {settings.graph_store}")
    logger.info(f"Max Loop Iterations: {settings.max_loop}")
    logger.info("=" * 60)

    storage_instance = create_storage()
    tool_registry = create_tool_registry()
    runner_instance = GraphRunner(tool_registry, storage_instance, max_iterations=settings.max_loop)

    # Start cleanup task if using memory storage
    if isinstance(storage_instance, MemoryStorage):
        await storage_instance.start_cleanup_task()

    # Override dependencies
    from app.api.routers import get_graph_runner, get_storage

    def get_storage_dep() -> MemoryStorage | SQLiteStorage:
        return storage_instance

    def get_runner_dep() -> GraphRunner:
        return runner_instance

    app.dependency_overrides[get_storage] = get_storage_dep
    app.dependency_overrides[get_graph_runner] = get_runner_dep

    yield

    # Shutdown
    logger.info("Shutting down...")

    # Cancel running tasks
    if runner_instance:
        for run_id, task in list(runner_instance._running_tasks.items()):
            if not task.done():
                logger.info(f"Cancelling run {run_id}")
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

    # Stop cleanup task
    if isinstance(storage_instance, MemoryStorage):
        await storage_instance.stop_cleanup_task()

    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Tredence Workflow Engine",
    description="Minimal workflow/graph engine for executing Python-based node graphs",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware (permissive for local testing)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    """Handle ValueError exceptions."""
    return JSONResponse(
        status_code=400,
        content={"status": "error", "error": {"code": "VALIDATION_ERROR", "message": str(exc)}},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error": {"code": "INTERNAL_ERROR", "message": "An internal error occurred"},
        },
    )


# Include routers
app.include_router(router, prefix="", tags=["workflow"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Tredence Workflow Engine",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )

