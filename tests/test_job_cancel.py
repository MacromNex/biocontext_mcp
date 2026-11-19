#!/usr/bin/env python3
"""Regression checks for cancelled job status."""

from __future__ import annotations

import sys
import tempfile
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from jobs.manager import JobManager, JobStatus  # noqa: E402


class JobCancelTests(unittest.TestCase):
    def test_cancel_job_preserves_cancelled_status(self) -> None:
        with tempfile.TemporaryDirectory(prefix="biocontext-cancel-") as tmp:
            root = Path(tmp)
            script = root / "sleep_job.py"
            script.write_text("import time\ntime.sleep(10)\n", encoding="utf-8")
            manager = JobManager(root)
            submitted = manager.submit_job(str(script), {}, "cancel-regression")
            time.sleep(0.2)
            cancelled = manager.cancel_job(submitted["job_id"])
            self.assertEqual(cancelled["status"], "success")
            time.sleep(1.0)
            status = manager.get_job_status(submitted["job_id"])
            self.assertEqual(status["status"], JobStatus.CANCELLED.value)


if __name__ == "__main__":
    unittest.main()
