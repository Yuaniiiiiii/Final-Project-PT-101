
import tkinter as tk
from tkinter import messagebox
import matplotlib.pyplot as plt


# CPU Scheduling Simulator
# This program compares FCFS, SJF, SRTF, and Round Robin.
# Each process has an ID, arrival time, and burst time.


# Helper Functions

def merge_segments(segments):
    # Combine neighboring blocks if the same process runs continuously.
    merged = []

    for pid, start, end in segments:
        if merged and merged[-1][0] == pid and merged[-1][2] == start:
            merged[-1] = (pid, merged[-1][1], end)
        else:
            merged.append((pid, start, end))

    return merged


def add_idle_segments(gantt):
    # Show IDLE when no process is ready to use the CPU.
    if not gantt:
        return []

    complete = []
    current_time = 0

    for pid, start, end in gantt:
        if start > current_time:
            complete.append(("IDLE", current_time, start))

        complete.append((pid, start, end))
        current_time = end

    return complete


def build_rows(processes, completion, first_start):
    # Calculate the different times for each process.
    rows = []

    for process in processes:
        pid = process["pid"]
        arrival = process["at"]
        burst = process["bt"]

        ct = completion[pid]
        tat = ct - arrival
        wt = tat - burst
        rt = first_start[pid] - arrival

        rows.append((pid, arrival, burst, ct, tat, wt, rt))

    return rows


def calculate_averages(rows):
    count = len(rows)

    avg_wt = sum(row[5] for row in rows) / count
    avg_tat = sum(row[4] for row in rows) / count
    avg_rt = sum(row[6] for row in rows) / count

    return avg_wt, avg_tat, avg_rt


def format_timeline(gantt):
    segments = add_idle_segments(gantt)

    return " | ".join(
        f"{pid}({start}-{end})"
        for pid, start, end in segments
    )


# Scheduling Algorithms


def fcfs(processes):
    # The process that arrives first gets the CPU first.
    order = sorted(processes, key=lambda p: (p["at"], p["idx"]))

    time = 0
    gantt = []
    completion = {}
    first_start = {}

    for process in order:
        if time < process["at"]:
            time = process["at"]

        start = time
        time += process["bt"]

        gantt.append((process["pid"], start, time))

        first_start[process["pid"]] = start
        completion[process["pid"]] = time

    return gantt, build_rows(processes, completion, first_start), []


def sjf(processes):
    # Choose the available process with the shortest burst time.
    remaining = list(processes)

    time = 0
    gantt = []
    completion = {}
    first_start = {}

    while remaining:
        available = [
            p for p in remaining
            if p["at"] <= time
        ]

        if not available:
            time = min(p["at"] for p in remaining)
            continue

        process = min(
            available,
            key=lambda p: (p["bt"], p["at"], p["idx"])
        )

        remaining.remove(process)

        start = time
        time += process["bt"]

        gantt.append((process["pid"], start, time))

        first_start[process["pid"]] = start
        completion[process["pid"]] = time

    return gantt, build_rows(processes, completion, first_start), []


def srtf(processes):
    # Always run the available process with the shortest remaining time.
    remaining_burst = {
        p["pid"]: p["bt"] for p in processes
    }

    time = 0
    completed = 0

    gantt = []
    completion = {}
    first_start = {}

    while completed < len(processes):

        available = [
            p for p in processes
            if p["at"] <= time
            and remaining_burst[p["pid"]] > 0
        ]

        if not available:
            next_arrival = min(
                p["at"] for p in processes
                if remaining_burst[p["pid"]] > 0
            )

            time = max(time, next_arrival)
            continue

        process = min(
            available,
            key=lambda p: (
                remaining_burst[p["pid"]],
                p["at"],
                p["idx"]
            )
        )

        pid = process["pid"]

        first_start.setdefault(pid, time)

        gantt.append((pid, time, time + 1))

        remaining_burst[pid] -= 1
        time += 1

        if remaining_burst[pid] == 0:
            completion[pid] = time
            completed += 1

    gantt = merge_segments(gantt)

    return gantt, build_rows(processes, completion, first_start), []


def round_robin(processes, quantum):
    # Each process gets a turn based on the time quantum.
    order = sorted(processes, key=lambda p: (p["at"], p["idx"]))

    remaining_burst = {
        p["pid"]: p["bt"] for p in processes
    }

    ready_queue = []
    next_process = 0
    time = 0
    completed = 0

    gantt = []
    trace = []
    completion = {}
    first_start = {}

    def add_arrivals():
        nonlocal next_process

        while (
            next_process < len(order)
            and order[next_process]["at"] <= time
        ):
            ready_queue.append(order[next_process])
            next_process += 1

    add_arrivals()

    while completed < len(processes):

        if not ready_queue:
            time = order[next_process]["at"]
            add_arrivals()
            continue

        process = ready_queue.pop(0)
        pid = process["pid"]

        first_start.setdefault(pid, time)

        run_time = min(quantum, remaining_burst[pid])

        start = time
        time += run_time

        remaining_burst[pid] -= run_time

        gantt.append((pid, start, time))

        trace.append((
            start,
            time,
            pid,
            run_time,
            remaining_burst[pid]
        ))

        add_arrivals()

        if remaining_burst[pid] > 0:
            ready_queue.append(process)
        else:
            completion[pid] = time
            completed += 1

    return gantt, build_rows(processes, completion, first_start), trace


# Gantt Chart


def show_gantt_all(results, processes):
    color_map = plt.cm.tab20

    color_of = {
        p["pid"]: color_map(i % 20)
        for i, p in enumerate(processes)
    }

    idle_color = "#bdbdbd"

    fig, axes = plt.subplots(
        len(results),
        1,
        figsize=(12, 2.5 * len(results)),
        squeeze=False
    )

    axes = axes.flatten()

    for ax, (name, (gantt, rows, trace)) in zip(
        axes, results.items()
    ):

        display_segments = add_idle_segments(gantt)

        for pid, start, end in display_segments:

            color = (
                idle_color if pid == "IDLE"
                else color_of[pid]
            )

            ax.barh(
                0,
                end - start,
                left=start,
                height=0.8,
                color=color,
                edgecolor="white"
            )

            text_color = "black" if pid == "IDLE" else "white"

            ax.text(
                (start + end) / 2,
                0,
                pid,
                ha="center",
                va="center",
                color=text_color,
                fontsize=9
            )

        end_time = max(segment[2] for segment in gantt)

        ticks = sorted(
            {segment[1] for segment in display_segments}
            | {segment[2] for segment in display_segments}
        )

        ax.set_xlim(0, end_time + 1)
        ax.set_xticks(ticks)
        ax.set_yticks([])
        ax.set_ylabel("CPU")
        ax.set_title(f"{name} - Gantt Chart", fontsize=10)
        ax.grid(axis="x", linestyle="--", alpha=0.3)

    axes[-1].set_xlabel("Time")

    fig.tight_layout()
    plt.show()


# Main Program / GUI


class SchedulerApp:

    def __init__(self, root):
        self.root = root

        root.title("CPU Scheduling Simulator")
        root.geometry("950x850")
        root.minsize(750, 600)

        tk.Label(
            root,
            text="CPU Scheduling Simulator",
            font=("Arial", 18, "bold")
        ).pack(pady=8)

        tk.Label(
            root,
            text="FCFS | SJF (Non-preemptive) | SRTF (Preemptive) | Round Robin",
            font=("Arial", 10)
        ).pack()

        tk.Label(
            root,
            text="Number of Processes:"
        ).pack(pady=(12, 0))

        self.n_entry = tk.Entry(
            root,
            width=10,
            justify="center"
        )

        self.n_entry.pack()

        tk.Button(
            root,
            text="Create Process Inputs",
            command=self.create_fields
        ).pack(pady=6)

        self.table = tk.Frame(root)
        self.table.pack(pady=5)

        self.rows = []

        tk.Label(
            root,
            text="Round Robin Time Quantum:"
        ).pack(pady=(10, 0))

        self.quantum_entry = tk.Entry(
            root,
            width=10,
            justify="center"
        )

        self.quantum_entry.insert(0, "2")
        self.quantum_entry.pack()

        tk.Button(
            root,
            text="Run All Scheduling Algorithms",
            bg="#b0c4de",
            command=self.run_simulation
        ).pack(pady=10)

        output_frame = tk.Frame(root)

        output_frame.pack(
            padx=10,
            pady=5,
            fill="both",
            expand=True
        )

        scrollbar = tk.Scrollbar(output_frame)
        scrollbar.pack(side="right", fill="y")

        self.output = tk.Text(
            output_frame,
            height=22,
            width=110,
            font=("Courier New", 9),
            yscrollcommand=scrollbar.set,
            wrap="none"
        )

        self.output.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.config(command=self.output.yview)

    def create_fields(self):

        try:
            process_count = int(self.n_entry.get())

            if process_count <= 0:
                raise ValueError

            if process_count > 30:
                messagebox.showerror(
                    "Input Limit",
                    "Please enter no more than 30 processes."
                )
                return

        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Enter a positive whole number of processes."
            )
            return

        for widget in self.table.winfo_children():
            widget.destroy()

        self.rows = []

        headers = [
            "PID",
            "Arrival Time (AT)",
            "Burst Time (BT)"
        ]

        for column, heading in enumerate(headers):

            tk.Label(
                self.table,
                text=heading,
                font=("Arial", 10, "bold")
            ).grid(
                row=0,
                column=column,
                padx=15,
                pady=5
            )

        for index in range(process_count):

            pid = f"P{index + 1}"

            tk.Label(
                self.table,
                text=pid
            ).grid(
                row=index + 1,
                column=0,
                pady=3
            )

            entries = []

            for column in range(1, 3):

                entry = tk.Entry(
                    self.table,
                    width=12,
                    justify="center"
                )

                entry.grid(
                    row=index + 1,
                    column=column,
                    padx=15,
                    pady=3
                )

                entries.append(entry)

            self.rows.append((pid, entries))

    def read_processes(self):

        if not self.rows:
            messagebox.showerror(
                "Missing Processes",
                "Create the process fields first."
            )
            return None

        processes = []

        try:

            for index, (pid, entries) in enumerate(self.rows):

                arrival = int(entries[0].get())
                burst = int(entries[1].get())

                if arrival < 0 or burst <= 0:
                    raise ValueError

                processes.append({
                    "idx": index,
                    "pid": pid,
                    "at": arrival,
                    "bt": burst
                })

        except ValueError:

            messagebox.showerror(
                "Invalid Process Data",
                "Fill in every field using whole numbers.\n"
                "Arrival Time must be 0 or greater, and "
                "Burst Time must be greater than 0."
            )

            return None

        return processes

    def run_simulation(self):

        processes = self.read_processes()

        if processes is None:
            return

        try:
            quantum = int(self.quantum_entry.get())

            if quantum <= 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Invalid Time Quantum",
                "Enter a positive whole number for the "
                "Round Robin time quantum."
            )

            return

        results = {
            "FCFS": fcfs(processes),
            "SJF (Non-preemptive)": sjf(processes),
            "SRTF (Preemptive)": srtf(processes),
            f"Round Robin (q={quantum})": round_robin(
                processes, quantum
            )
        }

        output = "CPU SCHEDULING RESULTS\n"
        output += "=" * 82 + "\n\n"

        averages = {}

        for name, (gantt, rows, trace) in results.items():

            output += f"=== {name} ===\n"

            output += (
                "Timeline: "
                + format_timeline(gantt)
                + "\n\n"
            )

            output += (
                f"{'PID':<8}{'AT':<8}{'BT':<8}{'CT':<8}"
                f"{'TAT':<8}{'WT':<8}{'RT':<8}\n"
            )

            output += "-" * 56 + "\n"

            for pid, at, bt, ct, tat, wt, rt in rows:

                output += (
                    f"{pid:<8}{at:<8}{bt:<8}{ct:<8}"
                    f"{tat:<8}{wt:<8}{rt:<8}\n"
                )

            avg_wt, avg_tat, avg_rt = calculate_averages(rows)

            averages[name] = (
                avg_wt,
                avg_tat,
                avg_rt
            )

            output += (
                f"\nAverage WT: {avg_wt:.2f}   "
                f"Average TAT: {avg_tat:.2f}   "
                f"Average RT: {avg_rt:.2f}\n"
            )

            if trace:

                output += (
                    f"\nRound Robin Trace "
                    f"(quantum = {quantum}):\n"
                )

                for start, end, pid, ran, remaining in trace:

                    status = (
                        "finished"
                        if remaining == 0
                        else f"remaining burst = {remaining}"
                    )

                    output += (
                        f"  t={start}-{end}: {pid} "
                        f"ran for {ran} unit(s) -> {status}\n"
                    )

            output += "\n"

        # Compare the average results of each algorithm.

        output += "=== ALGORITHM COMPARISON ===\n"

        output += (
            f"{'Algorithm':<28}{'Avg WT':<12}"
            f"{'Avg TAT':<12}{'Avg RT':<12}\n"
        )

        output += "-" * 64 + "\n"

        for name, (avg_wt, avg_tat, avg_rt) in averages.items():

            output += (
                f"{name:<28}{avg_wt:<12.2f}"
                f"{avg_tat:<12.2f}{avg_rt:<12.2f}\n"
            )

        best_wt = min(
            averages,
            key=lambda name: averages[name][0]
        )

        best_tat = min(
            averages,
            key=lambda name: averages[name][1]
        )

        best_rt = min(
            averages,
            key=lambda name: averages[name][2]
        )

        output += (
            f"\nLowest Average WT:  {best_wt}\n"
            f"Lowest Average TAT: {best_tat}\n"
            f"Lowest Average RT:  {best_rt}\n"
        )

        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, output)

        try:
            show_gantt_all(results, processes)

        except Exception as error:

            messagebox.showerror(
                "Chart Error",
                "The calculations completed, but the Gantt "
                f"chart could not be displayed.\n{error}"
            )


# Run the program.

if __name__ == "__main__":

    root = tk.Tk()

    app = SchedulerApp(root)

    root.mainloop()
