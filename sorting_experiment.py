"""
Sorting Algorithm Experiment
Compares insertion, merge, quick, heap sort and Python's built-in Timsort
on four dataset types across several input sizes.

HOW TO RUN:
    pip install matplotlib
    python sorting_experiment.py

OUTPUTS (saved in the same folder):
    results.csv          all raw averages
    table_largest_n.txt  the table for your paper (Table 1)
    random.png, sorted.png, reversed.png, nearly_sorted.png   graphs
"""

import csv
import heapq
import platform
import random
import statistics
import sys
import time

# ----------------------------------------------------------------------
# SETTINGS (change these if you want)
# ----------------------------------------------------------------------
SIZES = [500, 1000, 2000, 5000]   # input sizes to test
RUNS = 20                          # runs per test, averaged
INSERTION_MAX_N = 5000            # skip insertion sort above this size
SEED = 42                         # makes your datasets repeatable
NEARLY_SORTED_SWAP_FRACTION = 0.01  # swap 1% of elements

sys.setrecursionlimit(10000)


# ----------------------------------------------------------------------
# STEP 1: THE ALGORITHMS
# Each function takes a list and returns a NEW sorted list.
# ----------------------------------------------------------------------
def insertion_sort(arr):
    arr = arr.copy()
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key
    return arr


def merge_sort(arr):
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    pivot = arr[len(arr) // 2]
    smaller = [x for x in arr if x < pivot]
    equal = [x for x in arr if x == pivot]
    larger = [x for x in arr if x > pivot]
    return quick_sort(smaller) + equal + quick_sort(larger)


def heap_sort(arr):
    a = arr.copy()
    n = len(a)

    def sift_down(root, end):
        while True:
            child = 2 * root + 1
            if child > end:
                break
            if child + 1 <= end and a[child] < a[child + 1]:
                child += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                break

    for start in range(n // 2 - 1, -1, -1):
        sift_down(start, n - 1)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        sift_down(0, end - 1)
    return a


def timsort_builtin(arr):
    return sorted(arr)


ALGORITHMS = {
    "Insertion sort": insertion_sort,
    "Merge sort": merge_sort,
    "Quicksort": quick_sort,
    "Heap sort": heap_sort,
    "Timsort (built-in)": timsort_builtin,
}


# ----------------------------------------------------------------------
# STEP 2: THE DATASETS
# ----------------------------------------------------------------------
def make_datasets(n):
    random_data = [random.randint(0, n) for _ in range(n)]
    sorted_data = sorted(random_data)
    reversed_data = sorted_data[::-1]

    nearly = sorted_data.copy()
    for _ in range(max(1, int(n * NEARLY_SORTED_SWAP_FRACTION))):
        a, b = random.randrange(n), random.randrange(n)
        nearly[a], nearly[b] = nearly[b], nearly[a]

    return {
        "random": random_data,
        "sorted": sorted_data,
        "reversed": reversed_data,
        "nearly sorted": nearly,
    }


# ----------------------------------------------------------------------
# STEP 3: CORRECTNESS CHECK
# Every algorithm must match Python's sorted() before we trust its timing.
# ----------------------------------------------------------------------
def verify_algorithms():
    print("STEP 3: Verifying correctness...")
    test_data = make_datasets(300)
    all_ok = True
    for ds_name, data in test_data.items():
        expected = sorted(data)
        for algo_name, func in ALGORITHMS.items():
            ok = func(data) == expected
            all_ok = all_ok and ok
            if not ok:
                print(f"  FAILED: {algo_name} on {ds_name}")
    # also test edge cases
    for edge in ([], [1], [2, 1], [5, 5, 5, 5]):
        for algo_name, func in ALGORITHMS.items():
            if func(edge) != sorted(edge):
                print(f"  FAILED: {algo_name} on edge case {edge}")
                all_ok = False
    print("  All algorithms correct!\n" if all_ok else "  FIX ERRORS BEFORE CONTINUING.\n")
    return all_ok


# ----------------------------------------------------------------------
# STEP 4: TIMING
# ----------------------------------------------------------------------
import gc

def time_it(func, data):
    func(data)              # warm-up run, not timed
    gc.disable()
    start = time.perf_counter()
    func(data)
    elapsed = time.perf_counter() - start
    gc.enable()
    return elapsed


def run_benchmark():
    """Returns results[dataset][algorithm] = list of avg times (one per size).
    Missing tests (skipped insertion sort) are stored as None."""
    results = {}
    for n in SIZES:
        print(f"STEP 4: Testing n = {n} ...")
        datasets = make_datasets(n)
        for ds_name, data in datasets.items():
            for algo_name, func in ALGORITHMS.items():
                results.setdefault(ds_name, {}).setdefault(algo_name, [])
                if algo_name == "Insertion sort" and n > INSERTION_MAX_N:
                    results[ds_name][algo_name].append(None)
                    continue
                times = [time_it(func, data) for _ in range(RUNS)]
                results[ds_name][algo_name].append(statistics.median(times))
    print()
    return results


# ----------------------------------------------------------------------
# STEP 5: SAVE AND PRINT RESULTS
# ----------------------------------------------------------------------
def save_csv(results, filename="results.csv"):
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["dataset", "algorithm", "n", "avg_seconds"])
        for ds_name, algos in results.items():
            for algo_name, times in algos.items():
                for n, t in zip(SIZES, times):
                    writer.writerow([ds_name, algo_name, n, "" if t is None else f"{t:.6f}"])
    print(f"Saved {filename}")


def format_table(results, size_index=-1):
    n = SIZES[size_index]
    datasets = list(results.keys())
    lines = [f"Average sort time in seconds at n = {n}", ""]
    header = f"{'Algorithm':<20}" + "".join(f"{d:>16}" for d in datasets)
    lines.append(header)
    lines.append("-" * len(header))
    for algo_name in ALGORITHMS:
        row = f"{algo_name:<20}"
        for d in datasets:
            t = results[d][algo_name][size_index]
            row += f"{'skipped':>16}" if t is None else f"{t:>16.6f}"
        lines.append(row)
    return "\n".join(lines)


def save_table(results, filename="table_largest_n.txt"):
    table = format_table(results)
    with open(filename, "w") as f:
        f.write(table + "\n")
    print(table)
    print(f"\nSaved {filename}")


# ----------------------------------------------------------------------
# STEP 6: GRAPHS
# ----------------------------------------------------------------------
def make_graphs(results):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed. Run: pip install matplotlib")
        return

    for ds_name, algos in results.items():
        for variant in ("log", "zoom"):
            plt.figure(figsize=(7, 4.5))
            for algo_name, times in algos.items():
                if variant == "zoom" and algo_name == "Insertion sort":
                    continue
                xs = [n for n, t in zip(SIZES, times) if t is not None]
                ys = [t for t in times if t is not None]
                plt.plot(xs, ys, marker="o", label=algo_name)

            if variant == "log":
                plt.yscale("log")
                plt.title(f"Sort time on {ds_name} data (log scale)")
                plt.ylabel("Median time (seconds, log scale)")
            else:
                plt.title(f"Sort time on {ds_name} data (without insertion sort)")
                plt.ylabel("Median time (seconds)")

            plt.xlabel("Input size (n)")
            plt.legend()
            plt.grid(alpha=0.3)
            plt.tight_layout()
            fname = f"{ds_name.replace(' ', '_')}_{variant}.png"
            plt.savefig(fname, dpi=150)
            plt.close()
            print(f"Saved {fname}")


# ----------------------------------------------------------------------
# STEP 7: ENVIRONMENT INFO (for your Methods section)
# ----------------------------------------------------------------------
def print_environment():
    print("ENVIRONMENT (copy this into your Methods section):")
    print(f"  Python version: {platform.python_version()}")
    print(f"  Operating system: {platform.system()} {platform.release()}")
    print(f"  Processor: {platform.processor() or 'unknown'}")
    print(f"  Sizes tested: {SIZES}")
    print(f"  Runs per test: {RUNS}")
    print(f"  Random seed: {SEED}\n")


# ----------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------
if __name__ == "__main__":
    random.seed(SEED)
    print_environment()
    if verify_algorithms():
        results = run_benchmark()
        save_csv(results)
        save_table(results)
        make_graphs(results)
        print("\nDone! Send me the table above and the environment info.")
