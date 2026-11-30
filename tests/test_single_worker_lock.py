import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cloud_worker import acquire_worker_lock, release_worker_lock


class SingleWorkerLockTests(unittest.TestCase):
    def test_only_one_process_can_hold_the_worker_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            lock_path = Path(directory) / ".aion_worker.lock"
            with patch.dict(os.environ, {"AION_WORKER_LOCK_PATH": str(lock_path)}):
                first = acquire_worker_lock()
                self.assertIsNotNone(first)
                try:
                    second = acquire_worker_lock()
                    self.assertIsNone(second)
                finally:
                    release_worker_lock(first)

                third = acquire_worker_lock()
                self.assertIsNotNone(third)
                release_worker_lock(third)


if __name__ == "__main__":
    unittest.main()
