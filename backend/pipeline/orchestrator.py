"""
Pipeline Orchestrator – manages step-by-step ETL execution with tracking.
"""

from __future__ import annotations
import time
import threading
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Callable
from backend.utils.logger import get_logger

log = get_logger("pipeline.orchestrator")


class StageStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class StageResult:
    """Result of a single pipeline stage."""
    name: str
    status: StageStatus = StageStatus.PENDING
    started_at: str | None = None
    completed_at: str | None = None
    duration_seconds: float = 0.0
    rows_processed: int = 0
    message: str = ""
    error: str | None = None


@dataclass
class PipelineState:
    """Full pipeline execution state."""
    status: str = "idle"
    message: str = ""
    started_at: str | None = None
    elapsed_seconds: float | None = None
    error: str | None = None
    stages: list[dict] = field(default_factory=list)
    current_stage: str | None = None

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "message": self.message,
            "started_at": self.started_at,
            "elapsed_seconds": self.elapsed_seconds,
            "error": self.error,
            "stages": self.stages,
            "current_stage": self.current_stage,
        }


class PipelineOrchestrator:
    """
    Executes pipeline stages sequentially with full tracking.
    Thread-safe – only one pipeline run at a time.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._state = PipelineState()
        self._stage_results: list[StageResult] = []

    @property
    def state(self) -> PipelineState:
        return self._state

    @property
    def is_running(self) -> bool:
        return self._state.status == "running"

    def run(self, stages: list[tuple[str, Callable]]) -> PipelineState:
        """
        Execute a sequence of named stages.
        Each stage is a tuple of (name, callable).
        The callable should return an optional dict with 'rows_processed' and 'message'.
        """
        if not self._lock.acquire(blocking=False):
            self._state.status = "running"
            self._state.message = "Pipeline is already executing."
            return self._state

        try:
            return self._execute(stages)
        finally:
            self._lock.release()

    def _execute(self, stages: list[tuple[str, Callable]]) -> PipelineState:
        self._state = PipelineState(
            status="running",
            message="Pipeline started",
            started_at=datetime.now().isoformat(),
        )
        self._stage_results = [StageResult(name=name) for name, _ in stages]
        pipeline_start = time.time()

        log.info("=" * 60)
        log.info("PIPELINE STARTED")
        log.info("=" * 60)

        for i, (name, fn) in enumerate(stages):
            stage = self._stage_results[i]
            stage.status = StageStatus.RUNNING
            stage.started_at = datetime.now().isoformat()
            self._state.current_stage = name
            self._state.message = f"Running: {name}"
            self._state.elapsed_seconds = round(time.time() - pipeline_start, 1)
            self._state.stages = [self._stage_to_dict(s) for s in self._stage_results]

            log.info(f"-> Stage [{i+1}/{len(stages)}]: {name}")
            stage_start = time.time()

            try:
                result = fn()
                stage.duration_seconds = round(time.time() - stage_start, 2)
                stage.completed_at = datetime.now().isoformat()
                stage.status = StageStatus.SUCCESS

                if isinstance(result, dict):
                    stage.rows_processed = result.get("rows_processed", 0)
                    stage.message = result.get("message", "Completed")
                else:
                    stage.message = "Completed"

                log.info(f"  [OK] {name} ({stage.duration_seconds}s)")

            except Exception as e:
                stage.duration_seconds = round(time.time() - stage_start, 2)
                stage.completed_at = datetime.now().isoformat()
                stage.status = StageStatus.FAILED
                stage.error = str(e)

                log.error(f"  [FAIL] {name}: {e}")

                # Mark remaining stages as skipped
                for j in range(i + 1, len(stages)):
                    self._stage_results[j].status = StageStatus.SKIPPED

                self._state.status = "error"
                self._state.error = f"Stage '{name}' failed: {e}"
                self._state.message = f"Failed at: {name}"
                self._state.elapsed_seconds = round(time.time() - pipeline_start, 1)
                self._state.stages = [self._stage_to_dict(s) for s in self._stage_results]
                self._state.current_stage = None

                log.info("=" * 60)
                log.info(f"PIPELINE FAILED at stage: {name}")
                log.info("=" * 60)

                return self._state

        self._state.status = "success"
        self._state.message = "All stages completed"
        self._state.elapsed_seconds = round(time.time() - pipeline_start, 1)
        self._state.stages = [self._stage_to_dict(s) for s in self._stage_results]
        self._state.current_stage = None

        log.info("=" * 60)
        log.info(f"PIPELINE COMPLETED in {self._state.elapsed_seconds}s")
        log.info("=" * 60)

        return self._state

    @staticmethod
    def _stage_to_dict(stage: StageResult) -> dict:
        return {
            "name": stage.name,
            "status": stage.status.value,
            "started_at": stage.started_at,
            "completed_at": stage.completed_at,
            "duration_seconds": stage.duration_seconds,
            "rows_processed": stage.rows_processed,
            "message": stage.message,
            "error": stage.error,
        }


# Singleton orchestrator instance
_orchestrator = PipelineOrchestrator()


def get_orchestrator() -> PipelineOrchestrator:
    return _orchestrator
