import multiprocessing
import os
import tempfile
import time
from datetime import datetime, timezone
import unittest
from datetime import datetime, timezone
from pathlib import Path
from web.worker_state import claim_worker, finish_worker, get_worker_state

def _claim_child(path, barrier, release_event, results):
    barrier.wait()
    claimed, _ = claim_worker(os.getpid(), datetime.now(timezone.utc).isoformat(), path)
    results.put(claimed)
    if claimed:
        release_event.wait(5)
        finish_worker(os.getpid(), "idle", datetime.now(timezone.utc).isoformat(), db_path=path)

class WorkplaceSharedWorkerStateTests(unittest.TestCase):
    def test_only_one_process_can_claim_the_shared_queue(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "worker.sqlite3")
            context = multiprocessing.get_context("fork")
            # Initialize the database before racing workers; _connect also protects
            # this path, but preinitialization isolates the claim-serialization test.
            get_worker_state(path)
            barrier = context.Barrier(2)
            release_event = context.Event()
            results = context.Queue()
            workers = [context.Process(target=_claim_child, args=(path,barrier,release_event,results)) for _ in range(2)]
            for worker in workers:
                worker.start()
            outcomes = [results.get(timeout=5), results.get(timeout=5)]
            release_event.set()
            for worker in workers:
                worker.join(timeout=5)
            self.assertEqual(sorted(outcomes), [False, True])
            self.assertTrue(all(worker.exitcode == 0 for worker in workers))

    def test_owner_can_finish_and_reclaim(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "worker.sqlite3")
            claimed, _ = claim_worker(os.getpid(), datetime.now(timezone.utc).isoformat(), path)
            self.assertTrue(claimed)
            self.assertTrue(finish_worker(os.getpid(), "idle", datetime.now(timezone.utc).isoformat(), db_path=path))
            claimed, state = claim_worker(os.getpid(), datetime.now(timezone.utc).isoformat(), path)
            self.assertTrue(claimed)
            self.assertEqual(state["status"], "running")

if __name__ == "__main__":
    unittest.main()
