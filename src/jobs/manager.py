"""Job management for long-running tasks."""

import uuid
import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from loguru import logger

class JobStatus(Enum):
    """Job execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class JobManager:
    """Manages asynchronous job execution."""

    def __init__(self, jobs_dir: Path = None):
        """Initialize job manager.

        Args:
            jobs_dir: Directory to store job data (default: ./jobs)
        """
        self.jobs_dir = jobs_dir or Path(__file__).parent.parent.parent / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._running_jobs: Dict[str, subprocess.Popen] = {}
        self._cancel_requested: set[str] = set()
        self._state_lock = threading.Lock()
        logger.info(f"JobManager initialized with jobs_dir: {self.jobs_dir}")

    def submit_job(
        self,
        script_path: str,
        args: Dict[str, Any],
        job_name: str = None
    ) -> Dict[str, Any]:
        """Submit a new job for background execution.

        Args:
            script_path: Path to the script to run
            args: Arguments to pass to the script
            job_name: Optional name for the job

        Returns:
            Dict with job_id and status
        """
        job_id = str(uuid.uuid4())[:8]
        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        # Save job metadata
        metadata = {
            "job_id": job_id,
            "job_name": job_name or f"job_{job_id}",
            "script": script_path,
            "args": args,
            "status": JobStatus.PENDING.value,
            "submitted_at": datetime.now().isoformat(),
            "started_at": None,
            "completed_at": None,
            "error": None
        }

        self._save_metadata(job_id, metadata)

        # Start job in background
        self._start_job(job_id, script_path, args, job_dir)

        logger.info(f"Job {job_id} submitted: {job_name}")
        return {
            "status": "submitted",
            "job_id": job_id,
            "message": f"Job submitted. Use get_job_status('{job_id}') to check progress."
        }

    def _start_job(self, job_id: str, script_path: str, args: Dict, job_dir: Path):
        """Start job execution in background thread."""
        def run_job():
            metadata = self._load_metadata(job_id)
            metadata["status"] = JobStatus.RUNNING.value
            metadata["started_at"] = datetime.now().isoformat()
            self._save_metadata(job_id, metadata)

            try:
                # Build command
                cmd = [sys.executable, script_path]
                for key, value in args.items():
                    if value is None:
                        continue
                    # A list/tuple argument is written into this job's directory
                    # and passed to the script as a newline-delimited file path.
                    if isinstance(value, (list, tuple)):
                        list_file = job_dir / f"{key}.txt"
                        list_file.write_text(
                            "\n".join(str(item) for item in value) + "\n"
                        )
                        value = list_file
                    cmd.extend([f"--{key.replace('_', '-')}", str(value)])

                # Set output paths
                output_file = job_dir / "output.json"
                cmd.extend(["--output", str(output_file)])

                logger.info(f"Starting job {job_id}: {' '.join(cmd)}")

                # Run script
                log_file = job_dir / "job.log"
                with open(log_file, 'w') as log:
                    process = subprocess.Popen(
                        cmd,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        cwd=str(Path(script_path).parent.parent)
                    )
                    self._running_jobs[job_id] = process
                    process.wait()

                # cancel_job() records the cancellation before terminating the
                # process. Prefer that state over the process exit code so the
                # SIGTERM status cannot overwrite an explicit cancellation.
                with self._state_lock:
                    cancel_requested = job_id in self._cancel_requested
                persisted = self._load_metadata(job_id) or {}
                if cancel_requested or persisted.get("status") == JobStatus.CANCELLED.value:
                    metadata = persisted or metadata
                    metadata["status"] = JobStatus.CANCELLED.value
                    logger.info(f"Job {job_id} cancelled")
                elif process.returncode == 0:
                    metadata["status"] = JobStatus.COMPLETED.value
                    logger.info(f"Job {job_id} completed successfully")
                else:
                    metadata["status"] = JobStatus.FAILED.value
                    metadata["error"] = f"Process exited with code {process.returncode}"
                    logger.error(f"Job {job_id} failed with exit code {process.returncode}")

            except Exception as e:
                metadata["status"] = JobStatus.FAILED.value
                metadata["error"] = str(e)
                logger.error(f"Job {job_id} failed: {e}")

            finally:
                metadata["completed_at"] = datetime.now().isoformat()
                self._save_metadata(job_id, metadata)
                with self._state_lock:
                    self._running_jobs.pop(job_id, None)
                    self._cancel_requested.discard(job_id)

        thread = threading.Thread(target=run_job, daemon=True)
        thread.start()

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a submitted job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        result = {
            "job_id": job_id,
            "job_name": metadata.get("job_name"),
            "status": metadata["status"],
            "submitted_at": metadata.get("submitted_at"),
            "started_at": metadata.get("started_at"),
            "completed_at": metadata.get("completed_at")
        }

        if metadata["status"] == JobStatus.FAILED.value:
            result["error"] = metadata.get("error")

        return result

    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        """Get results of a completed job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        if metadata["status"] != JobStatus.COMPLETED.value:
            return {
                "status": "error",
                "error": f"Job not completed. Current status: {metadata['status']}"
            }

        # Load output
        job_dir = self.jobs_dir / job_id
        output_file = job_dir / "output.json"

        if output_file.exists():
            try:
                with open(output_file) as f:
                    result = json.load(f)
                return {"status": "success", "result": result}
            except Exception as e:
                return {"status": "error", "error": f"Failed to load result: {e}"}
        else:
            return {"status": "error", "error": "Output file not found"}

    def get_job_log(self, job_id: str, tail: int = 50) -> Dict[str, Any]:
        """Get log output from a job."""
        job_dir = self.jobs_dir / job_id
        log_file = job_dir / "job.log"

        if not log_file.exists():
            return {"status": "error", "error": f"Log not found for job {job_id}"}

        try:
            with open(log_file, 'r') as f:
                lines = f.readlines()
        except Exception as e:
            return {"status": "error", "error": f"Failed to read log: {e}"}

        return {
            "status": "success",
            "job_id": job_id,
            "log_lines": lines[-tail:] if tail else lines,
            "total_lines": len(lines)
        }

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        """Cancel a running job."""
        with self._state_lock:
            process = self._running_jobs.get(job_id)
            if process is None:
                return {"status": "error", "error": f"Job {job_id} not running"}
            self._cancel_requested.add(job_id)

        if process is not None:
            try:
                metadata = self._load_metadata(job_id)
                if metadata:
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata["completed_at"] = datetime.now().isoformat()
                    self._save_metadata(job_id, metadata)
                process.terminate()
                logger.info(f"Job {job_id} cancelled")
                return {"status": "success", "message": f"Job {job_id} cancelled"}
            except Exception as e:
                return {"status": "error", "error": f"Failed to cancel job: {e}"}

    def list_jobs(self, status: Optional[str] = None) -> Dict[str, Any]:
        """List all jobs, optionally filtered by status."""
        jobs = []
        try:
            for job_dir in self.jobs_dir.iterdir():
                if job_dir.is_dir():
                    metadata = self._load_metadata(job_dir.name)
                    if metadata:
                        if status is None or metadata["status"] == status:
                            jobs.append({
                                "job_id": metadata["job_id"],
                                "job_name": metadata.get("job_name"),
                                "status": metadata["status"],
                                "submitted_at": metadata.get("submitted_at")
                            })
        except Exception as e:
            return {"status": "error", "error": f"Failed to list jobs: {e}"}

        # Sort by submission time (newest first)
        jobs.sort(key=lambda x: x.get("submitted_at") or "", reverse=True)

        return {"status": "success", "jobs": jobs, "total": len(jobs)}

    def _save_metadata(self, job_id: str, metadata: Dict):
        """Save job metadata to disk atomically.

        Written to a temporary file in the same directory and moved into
        place with os.replace, so a concurrent _load_metadata never observes
        a half-written (or truncated) metadata.json.
        """
        try:
            meta_file = self.jobs_dir / job_id / "metadata.json"
            meta_file.parent.mkdir(parents=True, exist_ok=True)
            tmp_file = meta_file.with_suffix(".json.tmp")
            with open(tmp_file, 'w') as f:
                json.dump(metadata, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_file, meta_file)
        except Exception as e:
            logger.error(f"Failed to save metadata for job {job_id}: {e}")

    def _load_metadata(self, job_id: str) -> Optional[Dict]:
        """Load job metadata from disk."""
        try:
            meta_file = self.jobs_dir / job_id / "metadata.json"
            if meta_file.exists():
                with open(meta_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load metadata for job {job_id}: {e}")
        return None

# Global job manager instance
job_manager = JobManager()
