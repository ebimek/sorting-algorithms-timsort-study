"""
Pretty terminal version of the sorting experiment.

SETUP:
    pip install rich matplotlib

RUN (keep this file in the same folder as sorting_experiment.py):
    python sorting_experiment_pretty.py
"""

import random
import statistics

from rich.console import Console
from rich.panel import Panel
from rich.progress import (BarColumn, Progress, TextColumn,
                           TimeElapsedColumn, TaskProgressColumn)
from rich.table import Table

import sorting_experiment as se

console = Console()


def run_benchmark_pretty():
    results = {}
    total = len(se.SIZES) * 4 * len(se.ALGORITHMS)

    with Progress(
        TextColumn("[bold cyan]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Starting...", total=total)

        for n in se.SIZES:
            datasets = se.make_datasets(n)
            for ds_name, data in datasets.items():
                for algo_name, func in se.ALGORITHMS.items():
                    progress.update(
                        task,
                        description=f"n={n:<5} {ds_name:<14} {algo_name:<20}",
                    )
                    results.setdefault(ds_name, {}).setdefault(algo_name, [])
                    if algo_name == "Insertion sort" and n > se.INSERTION_MAX_N:
                        results[ds_name][algo_name].append(None)
                    else:
                        times = [se.time_it(func, data) for _ in range(se.RUNS)]
                        results[ds_name][algo_name].append(statistics.median(times))
                    progress.advance(task)
    return results


def show_table(results, size_index=-1):
    n = se.SIZES[size_index]
    table = Table(title=f"Average sort time (seconds) at n = {n}",
                  header_style="bold magenta")
    table.add_column("Algorithm", style="bold")
    for ds_name in results:
        table.add_column(ds_name, justify="right")

    for algo_name in se.ALGORITHMS:
        row = []
        for ds_name in results:
            t = results[ds_name][algo_name][size_index]
            row.append("skipped" if t is None else f"{t:.6f}")
        table.add_row(algo_name, *row)

    # highlight the fastest time in each column in green
    for col_index, ds_name in enumerate(results, start=1):
        times = {a: results[ds_name][a][size_index] for a in se.ALGORITHMS
                 if results[ds_name][a][size_index] is not None}
        best = min(times, key=times.get)
        row_index = list(se.ALGORITHMS).index(best)
        cell = table.columns[col_index]._cells[row_index]
        table.columns[col_index]._cells[row_index] = f"[bold green]{cell}[/]"

    console.print(table)
    console.print("[green]Green[/] = fastest in that column\n")


if __name__ == "__main__":
    random.seed(se.SEED)

    console.print(Panel.fit("[bold]Sorting Algorithm Experiment[/bold]\n"
                            f"Sizes: {se.SIZES}   Runs per test: {se.RUNS}",
                            border_style="cyan"))

    with console.status("Verifying correctness..."):
        ok = se.verify_algorithms()
    if not ok:
        console.print("[bold red]Fix the algorithm errors first.[/]")
        raise SystemExit

    console.print("[green]All algorithms verified.[/]\n")
    results = run_benchmark_pretty()

    show_table(results)
    se.save_csv(results)
    se.save_table(results)
    se.make_graphs(results)
    console.print("\n[bold green]Done![/] Send me the table and environment info.")
    se.print_environment()
