import argparse
import csv
from collections import deque
from dataclasses import dataclass


DEFAULT_GROUP_NAME = "NijatIsrafilov"


@dataclass
class Process:
    """A small process control block (PCB) used by the simulator."""

    process_id: int
    arrival_time: int
    running_time: int


def read_processes(file_name="processes.txt"):
    """Read process_id, arrival_time, running_time from a CSV text file."""
    processes = []
    with open(file_name, "r", newline="", encoding="utf-8-sig") as input_file:
        reader = csv.reader(input_file, skipinitialspace=True)
        for line_number, row in enumerate(reader, start=1):
            if not row or all(not cell.strip() for cell in row):
                continue
            # Permit the column heading shown in the assignment sample.
            if row[0].strip().lower() in ("process_id", "process id"):
                continue
            if len(row) != 3:
                raise ValueError(f"Line {line_number}: expected 3 comma-separated values")
            try:
                process_id, arrival, running = (int(value.strip()) for value in row)
            except ValueError as error:
                raise ValueError(f"Line {line_number}: all three values must be integers") from error
            if arrival < 0 or running <= 0:
                raise ValueError(f"Line {line_number}: arrival must be >= 0 and running time > 0")
            processes.append(Process(process_id, arrival, running))

    if not processes:
        raise ValueError("No process rows were found in processes.txt")
    ids = [process.process_id for process in processes]
    if len(ids) != len(set(ids)):
        raise ValueError("Each process_id must be unique")
    return sorted(processes, key=lambda process: (process.arrival_time, process.process_id))


def simulate_fcfs(processes):
    """First-Come-First-Served: run each ready process to completion."""
    timeline = []
    completion = {}
    clock = 0
    for process in processes:
        while clock < process.arrival_time:
            timeline.append(None)  # CPU is idle until the next arrival.
            clock += 1
        for _ in range(process.running_time):
            timeline.append(process.process_id)
            clock += 1
        completion[process.process_id] = clock
    return timeline, completion


def simulate_srtf(processes):
    """Shortest Remaining Time First: preempt if a shorter job is ready."""
    remaining = {process.process_id: process.running_time for process in processes}
    completion = {}
    timeline = []
    clock = 0
    done = 0

    while done < len(processes):
        ready = [p for p in processes if p.arrival_time <= clock and remaining[p.process_id] > 0]
        if not ready:
            timeline.append(None)
            clock += 1
            continue
        # Stable tie-break: shorter remaining time, then earlier arrival, then lower ID.
        current = min(ready, key=lambda p: (remaining[p.process_id], p.arrival_time, p.process_id))
        timeline.append(current.process_id)
        remaining[current.process_id] -= 1
        clock += 1
        if remaining[current.process_id] == 0:
            completion[current.process_id] = clock
            done += 1
    return timeline, completion


def simulate_round_robin(processes, quantum):
    """Round Robin: give each ready process up to quantum CPU time units."""
    if quantum <= 0:
        raise ValueError("Round Robin time quantum must be a positive integer")
    remaining = {process.process_id: process.running_time for process in processes}
    completion = {}
    timeline = []
    ready_queue = deque()
    next_process = 0
    clock = 0

    while len(completion) < len(processes):
        # Admit all processes that have arrived into the ready queue.
        while next_process < len(processes) and processes[next_process].arrival_time <= clock:
            ready_queue.append(processes[next_process])
            next_process += 1

        if not ready_queue:
            timeline.append(None)
            clock += 1
            continue

        current = ready_queue.popleft()
        run_for = min(quantum, remaining[current.process_id])
        for _ in range(run_for):
            timeline.append(current.process_id)
            clock += 1
            remaining[current.process_id] -= 1
            # New arrivals join behind processes already waiting in the queue.
            while next_process < len(processes) and processes[next_process].arrival_time <= clock:
                ready_queue.append(processes[next_process])
                next_process += 1

        if remaining[current.process_id] == 0:
            completion[current.process_id] = clock
        else:
            ready_queue.append(current)
    return timeline, completion


def make_report(processes, timeline, completion):
    """Calculate standard scheduling measures from the completion times."""
    waiting_times = []
    turnaround_times = []
    for process in processes:
        turnaround = completion[process.process_id] - process.arrival_time
        waiting = turnaround - process.running_time
        turnaround_times.append(turnaround)
        waiting_times.append(waiting)

    busy_slots = sum(slot is not None for slot in timeline)
    cpu_usage = (busy_slots / len(timeline) * 100) if timeline else 0.0
    return waiting_times, turnaround_times, cpu_usage


def write_output(file_name, algorithm_name, processes, timeline, completion):
    waiting, turnaround, cpu_usage = make_report(processes, timeline, completion)
    with open(file_name, "w", encoding="utf-8") as output_file:
        for time, process_id in enumerate(timeline):
            if process_id is None:
                output_file.write(f"time {time}: idle\n")
            else:
                output_file.write(f"time {time}: running process: {process_id}\n")
        output_file.write("\n")
        output_file.write(f"Scheduling algorithm: {algorithm_name}\n")
        output_file.write(f"Average waiting time: {sum(waiting) / len(waiting):.2f}\n")
        output_file.write(f"Average turnaround time: {sum(turnaround) / len(turnaround):.2f}\n")
        output_file.write(f"Average CPU usage: {cpu_usage:.2f} %\n")
    print(f"Created {file_name}")


def main():
    parser = argparse.ArgumentParser(description="Simulate three CPU scheduling algorithms.")
    parser.add_argument("--input", default="processes.txt", help="process CSV file (default: processes.txt)")
    parser.add_argument("--quantum", type=int, default=2, help="Round Robin quantum (default: 2)")
    parser.add_argument("--group", default=DEFAULT_GROUP_NAME, help="prefix for output filenames")
    args = parser.parse_args()

    try:
        processes = read_processes(args.input)
        if args.quantum <= 0:
            raise ValueError("Time quantum must be greater than zero")
    except (OSError, ValueError) as error:
        print(f"Input error: {error}")
        return

    simulations = [
        ("FCFS", f"{args.group}_FCRS.txt", simulate_fcfs(processes)),
        ("SRTF", f"{args.group}_SRTF.txt", simulate_srtf(processes)),
        ("Round Robin (quantum={})".format(args.quantum), f"{args.group}_RR.txt",
         simulate_round_robin(processes, args.quantum)),
    ]
    for algorithm_name, file_name, (timeline, completion) in simulations:
        write_output(file_name, algorithm_name, processes, timeline, completion)

    print("All simulations are complete.")
    print(f"Output prefix: {args.group}")


if __name__ == "__main__":
    main()
