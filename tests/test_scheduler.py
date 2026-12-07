"""Grouped checks for sample, textbook, idle, and Round Robin cases.

Run from the project folder with: python -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_FOLDER))

from scheduler import Process, make_report, simulate_fcfs, simulate_round_robin, simulate_srtf


def processes(rows):
    return [Process(*row) for row in rows]


class SchedulingTests(unittest.TestCase):
    def test_assignment_sample_fcfs_timeline_and_metrics(self):
        jobs = processes([(1, 0, 2), (2, 1, 1)])
        timeline, completed = simulate_fcfs(jobs)
        self.assertEqual(timeline, [1, 1, 2])
        waiting, turnaround, cpu = make_report(jobs, timeline, completed)
        self.assertEqual(sum(waiting) / 2, 0.5)
        # Standard definition gives 2.0; the assignment's printed 1.5 is inconsistent.
        self.assertEqual(sum(turnaround) / 2, 2.0)
        self.assertEqual(cpu, 100.0)

    def test_textbook_workload_srtf_average(self):
        jobs = processes([(1, 0, 8), (2, 1, 4), (3, 2, 9), (4, 3, 5)])
        timeline, completed = simulate_srtf(jobs)
        waiting, turnaround, cpu = make_report(jobs, timeline, completed)
        self.assertEqual(sum(waiting) / len(jobs), 6.5)
        self.assertEqual(sum(turnaround) / len(jobs), 13.0)
        self.assertEqual(cpu, 100.0)

    def test_idle_gaps_are_counted(self):
        jobs = processes([(1, 2, 3), (2, 3, 2), (3, 10, 1), (4, 10, 4), (5, 11, 2)])
        timeline, completed = simulate_fcfs(jobs)
        waiting, turnaround, cpu = make_report(jobs, timeline, completed)
        self.assertEqual(timeline[:2], [None, None])
        self.assertEqual(timeline[7:10], [None, None, None])
        self.assertEqual(sum(waiting) / len(jobs), 1.4)
        self.assertEqual(sum(turnaround) / len(jobs), 3.8)
        self.assertAlmostEqual(cpu, 70.5882352941)

    def test_round_robin_arrival_at_quantum_end_goes_first(self):
        jobs = processes([(1, 0, 4), (2, 2, 1)])
        timeline, _ = simulate_round_robin(jobs, quantum=2)
        self.assertEqual(timeline, [1, 1, 2, 1, 1])

    def test_round_robin_process_can_use_multiple_turns(self):
        jobs = processes([(1, 0, 5)])
        timeline, _ = simulate_round_robin(jobs, quantum=2)
        self.assertEqual(timeline, [1, 1, 1, 1, 1])


if __name__ == "__main__":
    unittest.main()
