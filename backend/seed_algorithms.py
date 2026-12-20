#!/usr/bin/env python3
"""Seed the algorithm/data-structure reference library.

Idempotent: entries are upserted by slug, and child rows (steps, diagrams,
complexities, attributes) are replaced so edits here always win.

Usage (inside the api container, from /app):
    python seed_algorithms.py
    python seed_algorithms.py --dry-run
"""
import argparse
import html
import sys

from app import create_app, db
from app.models import (
    Algorithm,
    AlgorithmAttribute,
    AlgorithmCategory,
    AlgorithmComplexity,
    AlgorithmDiagram,
    AlgorithmStep,
)


# ---------------------------------------------------------------------------
# Diagram helpers — the markup uses the .dg-* classes defined in index.css
# ---------------------------------------------------------------------------

def _canvas(inner: str) -> str:
    return f'<div class="dg-canvas">{inner}</div>'


def _cells(values, hot=()) -> str:
    hot = set(hot)
    parts = []
    for index, value in enumerate(values):
        cls = "dg-cell hot" if (index in hot or value in hot) else "dg-cell"
        parts.append(f'<span class="{cls}">{html.escape(str(value))}</span>')
    return f'<div class="dg-cells">{"".join(parts)}</div>'


def _arrow() -> str:
    return '<div class="dg-arrow">↓</div>'


def _note(text: str) -> str:
    return f'<div class="dg-note">{text}</div>'


def _buckets(pairs) -> str:
    out = []
    for label, values in pairs:
        out.append(
            f'<div class="dg-bucket"><div class="dg-bucket-label">{html.escape(label)}</div>'
            f'{_cells(values)}</div>'
        )
    return f'<div class="dg-buckets">{"".join(out)}</div>'


def _chain(nodes, note: str | None = None) -> str:
    parts = []
    for index, node in enumerate(nodes):
        parts.append(f'<span class="dg-node">{html.escape(str(node))}</span>')
        if index != len(nodes) - 1:
            parts.append('<span class="dg-link">→</span>')
    body = f'<div class="dg-chain">{"".join(parts)}</div>'
    return body + (_note(note) if note else "")


def _stack(values, top_index: int | None = None) -> str:
    rows = []
    for index, value in enumerate(values):
        cls = "dg-cell hot" if index == top_index else "dg-cell"
        rows.append(f'<span class="{cls}">{html.escape(str(value))}</span>')
    return f'<div class="dg-col">{"".join(reversed(rows))}</div>'


def _ascii(art: str, note: str | None = None) -> str:
    body = f'<pre class="dg-ascii">{html.escape(art.strip(chr(10)))}</pre>'
    return body + (_note(note) if note else "")


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------

CATEGORIES = [
    {
        "slug": "sorting",
        "title": "Sorting Algorithms",
        "description": "The eleven sorts worth knowing for interviews: the six comparison sorts, the two hybrid/advanced ones, and the three that beat O(n log n) by not comparing.",
        "sort_order": 1,
    },
    {
        "slug": "data-structures",
        "title": "Data Structures",
        "description": "The containers every interview builds on: arrays, lists, stacks, queues, hash tables, trees, heaps, tries and graphs — with the operations and costs that matter.",
        "sort_order": 2,
    },
]

SORTING = [
    {
        "slug": "bubble-sort",
        "name": "Bubble Sort",
        "tagline": "Repeatedly swap adjacent out-of-order pairs; each pass bubbles the largest remaining value to the end.",
        "definition": """Bubble sort walks the array comparing neighbours and swapping any pair that is out of order. After one full pass the largest value has "bubbled" to the last position, so the next pass can stop one slot earlier.

It is the classic teaching sort: easy to reason about, but it does the most swaps of any O(n²) sort. A single `swapped` flag turns the best case into O(n) when the input is already sorted.""",
        "python_example": """def bubble_sort(values):
    items = values[:]
    for end in range(len(items) - 1, 0, -1):
        swapped = False
        for i in range(end):
            if items[i] > items[i + 1]:
                items[i], items[i + 1] = items[i + 1], items[i]
                swapped = True
        if not swapped:          # already ordered: stop early
            break
    return items


print(bubble_sort([5, 1, 4, 2, 8]))   # [1, 2, 4, 5, 8]""",
        "steps": [
            ("Start at the left", "Compare the first pair of neighbours and swap them if the left one is larger."),
            ("Walk to the end", "Repeat the comparison for every adjacent pair. The largest value ends up in the last slot."),
            ("Shrink the range", "Ignore the sorted tail and repeat the pass over the remaining prefix."),
            ("Stop when clean", "If a full pass makes no swaps, the array is sorted — return early."),
        ],
        "diagrams": [
            (
                "One pass moves the largest value to the end",
                "Bold cells are the pair being compared.",
                _canvas(_cells([5, 1, 4, 2, 8], hot=(0, 1)) + _arrow() + _cells([1, 5, 4, 2, 8], hot=(1, 2)) + _arrow() + _cells([1, 4, 5, 2, 8], hot=(2, 3)) + _arrow() + _cells([1, 4, 2, 5, 8], hot=(3, 4)) + _arrow() + _cells([1, 4, 2, 5, 8], hot=(4,))),
            ),
            (
                "Each pass shortens the unsorted prefix",
                "After four passes every slot is fixed.",
                _canvas(_ascii("""pass 1: [5 1 4 2 8] -> [1 4 2 5 | 8]
pass 2: [1 4 2 5 | 8] -> [1 2 4 | 5 8]
pass 3: [1 2 4 | 5 8] -> [1 2 | 4 5 8]
pass 4: [1 2 | 4 5 8] -> [1 | 2 4 5 8]""")),
            ),
        ],
        "complexities": [
            ("Best", "O(n)", "Already sorted and the early-exit flag fires after one pass.", "good"),
            ("Average", "O(n²)", "About n²/2 comparisons and n²/4 swaps.", "bad"),
            ("Worst", "O(n²)", "Reverse-sorted input swaps on every comparison.", "bad"),
            ("Space", "O(1)", "Only the loop counters and a temp for the swap.", "good"),
        ],
        "attributes": [
            ("Family", "Comparison"),
            ("Stable", "Yes"),
            ("In-place", "Yes"),
            ("Adaptive", "Yes, with the swapped flag"),
        ],
        "when_to_use": [
            "Teaching or whiteboard explanation of sorting basics",
            "Arrays with fewer than ~10 elements",
            "Detecting whether an array is already sorted (O(n) with the flag)",
        ],
        "when_not_to_use": [
            "Any real workload — insertion sort beats it on the same inputs",
            "Large n, where O(n²) comparisons and swaps dominate",
        ],
        "interview_note": "Rarely asked to implement. The usual question is why the best case is O(n) and how the `swapped` flag achieves it.",
    },
    {
        "slug": "selection-sort",
        "name": "Selection Sort",
        "tagline": "Scan for the smallest remaining value and swap it into the next slot — exactly one swap per position.",
        "definition": """Selection sort divides the array into a sorted prefix and an unsorted suffix. On each iteration it scans the suffix for the minimum and swaps it to the front of the suffix.

The number of comparisons is fixed at n(n−1)/2 regardless of input, but it performs at most n−1 swaps, which matters when writes are expensive and comparisons are cheap.""",
        "python_example": """def selection_sort(values):
    items = values[:]
    for i in range(len(items) - 1):
        smallest = i
        for j in range(i + 1, len(items)):
            if items[j] < items[smallest]:
                smallest = j
        if smallest != i:
            items[i], items[smallest] = items[smallest], items[i]
    return items


print(selection_sort([64, 25, 12, 22, 11]))   # [11, 12, 22, 25, 64]""",
        "steps": [
            ("Mark the slot", "The first unsorted index is where the next smallest value belongs."),
            ("Find the minimum", "Scan the rest of the array, remembering the index of the smallest value."),
            ("Swap once", "Exchange that value with the marked slot. The sorted prefix grows by one."),
            ("Repeat", "Advance the slot until the whole array is sorted."),
        ],
        "diagrams": [
            (
                "Find the minimum, then swap it forward",
                "The scan looks at the whole unsorted suffix.",
                _canvas(_cells([64, 25, 12, 22, 11], hot=(4,)) + _arrow() + _cells([11, 25, 12, 22, 64], hot=(0, 4))),
            ),
            (
                "The sorted prefix grows one slot per pass",
                "Unlike bubble sort, values jump straight into place.",
                _canvas(_ascii("""[64 25 12 22 11]
[11 | 25 12 22 64]
[11 12 | 25 22 64]
[11 12 22 | 25 64]
[11 12 22 25 | 64]""")),
            ),
        ],
        "complexities": [
            ("Best", "O(n²)", "Still scans the whole suffix — no early exit exists.", "bad"),
            ("Average", "O(n²)", "n(n−1)/2 comparisons every time.", "bad"),
            ("Worst", "O(n²)", "Same as every other case.", "bad"),
            ("Space", "O(1)", "In-place, at most n−1 swaps.", "good"),
        ],
        "attributes": [
            ("Family", "Comparison"),
            ("Stable", "No"),
            ("In-place", "Yes"),
            ("Adaptive", "No"),
        ],
        "when_to_use": [
            "Writes are expensive and you want to minimise swaps",
            "Memory is extremely tight (O(1) extra space)",
            "n is small",
        ],
        "when_not_to_use": [
            "Nearly-sorted data — insertion sort exploits that, selection sort cannot",
            "Anything where stability matters",
        ],
        "interview_note": "The interesting property is the swap count: at most n−1, versus O(n²) for bubble and insertion sort.",
    },
    {
        "slug": "insertion-sort",
        "name": "Insertion Sort",
        "tagline": "Grow a sorted prefix by inserting each new value into its correct place, shifting larger values right.",
        "definition": """Insertion sort keeps a sorted prefix and inserts one new element per iteration. It walks the value leftwards, shifting every larger element one slot right, and drops the value into the gap.

It is the best of the simple sorts: O(n) on nearly-sorted input, stable, in-place, and online (it can sort data as it arrives). Production sorts — including Timsort — switch to it for short runs.""",
        "python_example": """def insertion_sort(values):
    items = values[:]
    for i in range(1, len(items)):
        current = items[i]
        j = i - 1
        while j >= 0 and items[j] > current:
            items[j + 1] = items[j]
            j -= 1
        items[j + 1] = current
    return items


print(insertion_sort([9, 5, 1, 4, 3]))   # [1, 3, 4, 5, 9]""",
        "steps": [
            ("Take the next value", "Everything left of index i is already sorted."),
            ("Shift larger values right", "Walk left while values exceed the current one, moving each into the next slot."),
            ("Insert", "Drop the value into the gap that the shifting opened."),
            ("Advance", "Repeat until the array is consumed."),
        ],
        "diagrams": [
            (
                "Inserting 4 into [1, 5, 9]",
                "5 and 9 shift right, 4 lands in the gap.",
                _canvas(_cells([1, 5, 9, 4], hot=(3,)) + _arrow() + _cells([1, 5, 9, 9]) + _arrow() + _cells([1, 5, 5, 9]) + _arrow() + _cells([1, 4, 5, 9], hot=(1,))),
            ),
            (
                "Cost depends on how far values travel",
                "Nearly-sorted data barely shifts anything.",
                _canvas(_ascii("""sorted:    [1 2 3 4 5]  -> 4 comparisons, 0 shifts   O(n)
reversed:  [5 4 3 2 1]  -> 10 comparisons, 10 shifts O(n^2)""")),
            ),
        ],
        "complexities": [
            ("Best", "O(n)", "Each element is already in place: one comparison per element.", "good"),
            ("Average", "O(n²)", "About n²/4 comparisons and shifts.", "bad"),
            ("Worst", "O(n²)", "Reverse-sorted input shifts every element across the prefix.", "bad"),
            ("Space", "O(1)", "In-place, one temp variable.", "good"),
        ],
        "attributes": [
            ("Family", "Comparison"),
            ("Stable", "Yes"),
            ("In-place", "Yes"),
            ("Online", "Yes"),
        ],
        "when_to_use": [
            "Small arrays (n < 16) — it beats merge sort in practice",
            "Nearly-sorted data",
            "Sorting a stream as values arrive",
            "As the base case inside quick sort or Timsort",
        ],
        "when_not_to_use": [
            "Large, randomly ordered inputs",
            "When you need O(n log n) worst-case guarantees",
        ],
        "interview_note": "Expect “why is insertion sort used inside real sorts?” — the answer is constant factors on short runs plus O(n) behaviour on nearly-sorted input.",
    },
    {
        "slug": "merge-sort",
        "name": "Merge Sort",
        "tagline": "Split until each piece has one element, then merge sorted halves pairwise.",
        "definition": """Merge sort is divide and conquer: split the array in half, sort each half recursively, then merge the two sorted halves in linear time.

The recursion tree has log n levels and each level does O(n) merging, giving O(n log n) in every case. It needs O(n) auxiliary space for the merge buffer, and it is stable if the merge takes from the left run on ties.""",
        "python_example": """def merge_sort(values):
    if len(values) <= 1:
        return values[:]

    mid = len(values) // 2
    left = merge_sort(values[:mid])
    right = merge_sort(values[mid:])

    merged, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:      # <= keeps the sort stable
            merged.append(left[i]); i += 1
        else:
            merged.append(right[j]); j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


print(merge_sort([38, 27, 43, 3, 9, 82, 10]))   # [3, 9, 10, 27, 38, 43, 82]""",
        "steps": [
            ("Divide", "Split the array at the midpoint into two halves."),
            ("Recurse", "Sort both halves with the same procedure; a single element is sorted by definition."),
            ("Merge", "Walk both sorted halves with two pointers, always taking the smaller head."),
            ("Copy back", "Append whatever remains, then return the merged run."),
        ],
        "diagrams": [
            (
                "Divide down to single elements",
                "log n levels of splitting.",
                _canvas(_ascii("""            [38 27 43 3 9 82 10]
           /                    \\
     [38 27 43]            [3 9 82 10]
     /        \\             /        \\
 [38]     [27 43]       [3 9]     [82 10]
           /    \\        /   \\      /    \\
        [27]  [43]     [3]  [9]  [82]  [10]""")),
            ),
            (
                "Merge two sorted runs with two pointers",
                "Take the smaller head each step; ties go left to stay stable.",
                _canvas(_cells([3, 9, 10], hot=(0,)) + _cells([27, 38, 43], hot=(0,)) + _arrow() + _cells([3, 9, 10, 27, 38, 43])),
            ),
        ],
        "complexities": [
            ("Best", "O(n log n)", "Always splits and merges the full tree.", "good"),
            ("Average", "O(n log n)", "log n levels × O(n) merging.", "good"),
            ("Worst", "O(n log n)", "No input makes it worse — no pivot luck involved.", "good"),
            ("Space", "O(n)", "Merge buffer plus recursion stack.", "mid"),
        ],
        "attributes": [
            ("Family", "Comparison"),
            ("Stable", "Yes"),
            ("In-place", "No"),
            ("Guarantee", "O(n log n) worst case"),
        ],
        "when_to_use": [
            "You need a guaranteed O(n log n) worst case",
            "Stability is required",
            "Sorting linked lists (merging needs no random access)",
            "External sorting of data that does not fit in memory",
        ],
        "when_not_to_use": [
            "Memory is tight — O(n) extra is required",
            "You want in-place sorting on arrays",
        ],
        "interview_note": "The stable-merge detail (`<=` rather than `<`) is a common follow-up, as is counting inversions with the same merge.",
    },
    {
        "slug": "quick-sort",
        "name": "Quick Sort",
        "tagline": "Partition around a pivot so smaller values go left and larger go right, then recurse on both sides.",
        "definition": """Quick sort picks a pivot, partitions the array so everything smaller sits to its left and everything larger to its right, then recursively sorts both partitions. The pivot ends up in its final position after each partition.

Its average case is O(n log n) with excellent constant factors and no extra array, but a bad pivot sequence (already-sorted input with a first-element pivot) degrades to O(n²). Random or median-of-three pivots make that vanishingly unlikely.""",
        "python_example": """import random

def quick_sort(values):
    items = values[:]
    _sort(items, 0, len(items) - 1)
    return items

def _sort(items, low, high):
    if low >= high:
        return
    pivot_index = _partition(items, low, high)
    _sort(items, low, pivot_index - 1)
    _sort(items, pivot_index + 1, high)

def _partition(items, low, high):
    pivot = items[high]                 # Lomuto partition
    i = low - 1
    for j in range(low, high):
        if items[j] <= pivot:
            i += 1
            items[i], items[j] = items[j], items[i]
    items[i + 1], items[high] = items[high], items[i + 1]
    return i + 1


print(quick_sort([10, 7, 8, 9, 1, 5]))   # [1, 5, 7, 8, 9, 10]""",
        "steps": [
            ("Choose a pivot", "Last element, random, or median-of-three."),
            ("Partition", "Scan with two pointers, moving smaller values to the left region."),
            ("Place the pivot", "Swap it between the two regions — it is now final."),
            ("Recurse", "Sort the left and right partitions; stop when a partition has ≤ 1 element."),
        ],
        "diagrams": [
            (
                "Partition around pivot 5",
                "Left region ≤ pivot, right region > pivot.",
                _canvas(_cells([3, 1, 2, 5, 9, 8], hot=(3,)) + _arrow() + _cells([3, 1, 2], hot=(0, 1, 2)) + _cells([5], hot=(0,)) + _cells([9, 8], hot=(0, 1))),
            ),
            (
                "Recursion on both partitions",
                "The pivot is fixed forever after its partition.",
                _canvas(_ascii("""[3 1 2 5 9 8]  pivot 5
       |
  [3 1 2] 5 [9 8]
     |         |
 [1 2] 3     8 9
   |
 1 2

result: 1 2 3 5 8 9""")),
            ),
        ],
        "complexities": [
            ("Best", "O(n log n)", "Pivot splits the array roughly in half each time.", "good"),
            ("Average", "O(n log n)", "Random pivots split near the middle on average.", "good"),
            ("Worst", "O(n²)", "Already-sorted input with a first/last-element pivot.", "bad"),
            ("Space", "O(log n)", "Recursion stack; O(n) in the worst case.", "mid"),
        ],
        "attributes": [
            ("Family", "Comparison"),
            ("Stable", "No"),
            ("In-place", "Yes (Lomuto/Hoare)"),
            ("Cache-friendly", "Yes — sequential scans"),
        ],
        "when_to_use": [
            "General-purpose in-memory sorting where constant factors matter",
            "You want in-place sorting with O(log n) stack",
            "You can randomise or median-of-three the pivot",
        ],
        "when_not_to_use": [
            "Adversarial input with a predictable pivot",
            "Stability is required",
            "You need a worst-case guarantee",
        ],
        "interview_note": "The classic follow-ups: why is the worst case O(n²), how do you avoid it, and how does quickselect find the k-th element in O(n) average.",
    },
    {
        "slug": "heap-sort",
        "name": "Heap Sort",
        "tagline": "Build a max-heap, then repeatedly swap the root to the end and sift the new root down.",
        "definition": """Heap sort treats the array as a complete binary tree. It first builds a max-heap in O(n), so the largest value sits at index 0. It then swaps that value with the last slot, shrinks the heap by one, and sifts the new root down — repeating until the heap is empty.

Everything happens in place and the worst case is O(n log n), which makes it the only comparison sort with both properties. The catch is poor cache locality and no stability.""",
        "python_example": """def heap_sort(values):
    items = values[:]
    n = len(items)

    for start in range(n // 2 - 1, -1, -1):     # build max-heap
        _sift_down(items, start, n)

    for end in range(n - 1, 0, -1):
        items[0], items[end] = items[end], items[0]
        _sift_down(items, 0, end)
    return items

def _sift_down(items, root, size):
    while True:
        largest = root
        left, right = 2 * root + 1, 2 * root + 2
        if left < size and items[left] > items[largest]:
            largest = left
        if right < size and items[right] > items[largest]:
            largest = right
        if largest == root:
            return
        items[root], items[largest] = items[largest], items[root]
        root = largest


print(heap_sort([12, 11, 13, 5, 6, 7]))   # [5, 6, 7, 11, 12, 13]""",
        "steps": [
            ("Heapify", "Sift down every internal node from the last parent to the root — O(n) total."),
            ("Extract the max", "Swap the root with the last heap slot; the largest value is now sorted."),
            ("Shrink", "Decrease the heap size by one so the sorted tail is excluded."),
            ("Sift", "Push the new root down until the heap property holds again."),
        ],
        "diagrams": [
            (
                "Array positions map onto a complete tree",
                "Children of i are 2i+1 and 2i+2.",
                _canvas(_ascii("""            9
          /   \\
         7     8
        / \\   /
       5   6 2

array: [9, 7, 8, 5, 6, 2]""")),
            ),
            (
                "Swap root to the end, sift the new root down",
                "The sorted tail grows from the right.",
                _canvas(_cells([9, 7, 8, 5, 6, 2], hot=(0,)) + _arrow() + _cells([2, 7, 8, 5, 6, 9], hot=(0, 5)) + _arrow() + _cells([8, 7, 2, 5, 6, 9], hot=(0, 2))),
            ),
        ],
        "complexities": [
            ("Best", "O(n log n)", "Heapify is O(n) but extraction is still log n per element.", "good"),
            ("Average", "O(n log n)", "n extractions × O(log n) sift.", "good"),
            ("Worst", "O(n log n)", "No input degrades it.", "good"),
            ("Space", "O(1)", "Fully in-place, iterative sift.", "good"),
        ],
        "attributes": [
            ("Family", "Comparison"),
            ("Stable", "No"),
            ("In-place", "Yes"),
            ("Guarantee", "O(n log n) worst case"),
        ],
        "when_to_use": [
            "You need O(n log n) worst case with O(1) extra space",
            "Embedded or memory-constrained environments",
            "As the fallback for introsort when quick sort recurses too deep",
        ],
        "when_not_to_use": [
            "You need stability",
            "Raw speed matters — quick sort is usually faster in practice",
            "Linked structures without random access",
        ],
        "interview_note": "Two facts get asked: heapify is O(n) (not O(n log n)), and heap sort is not stable because the swap jumps values across the array.",
    },
    {
        "slug": "shell-sort",
        "name": "Shell Sort",
        "tagline": "Insertion sort over shrinking gaps, so values move long distances early and short ones late.",
        "definition": """Shell sort generalises insertion sort to gapped subarrays. With gap g it sorts every subsequence of indices i, i+g, i+2g…; each pass uses a smaller gap until g = 1, which is plain insertion sort on a nearly-sorted array.

Large gaps move elements across the array quickly, so the final gap-1 pass has very little work left. The exact complexity depends on the gap sequence: Shell's original n/2 sequence is O(n²) worst case, while Knuth's (1, 4, 13, 40…) gives about O(n^1.5).""",
        "python_example": """def shell_sort(values):
    items = values[:]
    n = len(items)
    gap = 1
    while gap < n // 3:          # Knuth sequence: 1, 4, 13, 40, ...
        gap = 3 * gap + 1

    while gap >= 1:
        for i in range(gap, n):
            current = items[i]
            j = i
            while j >= gap and items[j - gap] > current:
                items[j] = items[j - gap]
                j -= gap
            items[j] = current
        gap //= 3
    return items


print(shell_sort([12, 34, 54, 2, 3]))   # [2, 3, 12, 34, 54]""",
        "steps": [
            ("Pick a gap sequence", "Start large — Knuth's 3g+1 sequence is a good default."),
            ("Gapped insertion sort", "Sort each subsequence with that gap using insertion sort."),
            ("Shrink the gap", "Divide the gap (by 3 for Knuth) and repeat."),
            ("Finish at gap 1", "The last pass is ordinary insertion sort on nearly-sorted data."),
        ],
        "diagrams": [
            (
                "Gap 4 compares elements four apart",
                "Each colour is one gapped subsequence.",
                _canvas(_cells([35, 33, 42, 10, 14, 19, 27, 44], hot=(0, 4)) + _arrow() + _cells([14, 33, 42, 10, 35, 19, 27, 44], hot=(0, 4))),
            ),
            (
                "Shrinking gaps end in a cheap gap-1 pass",
                "Most disorder is gone before the final insertion sort.",
                _canvas(_ascii("""gap 4:  [14 33 42 10 | 35 19 27 44]
gap 1:  [14 33 42 10 35 19 27 44]  (nearly sorted)
sorted: [10 14 19 27 33 35 42 44]""")),
            ),
        ],
        "complexities": [
            ("Best", "O(n log n)", "Depends heavily on the gap sequence.", "good"),
            ("Average", "≈O(n^1.3–1.5)", "Knuth's sequence lands around n^1.5.", "mid"),
            ("Worst", "O(n²)", "Shell's original n/2 sequence can still hit quadratic.", "bad"),
            ("Space", "O(1)", "In-place.", "good"),
        ],
        "attributes": [
            ("Family", "Comparison"),
            ("Stable", "No — gapped moves break ordering"),
            ("In-place", "Yes"),
            ("Adaptive", "Yes"),
        ],
        "when_to_use": [
            "You want better-than-quadratic without extra memory",
            "Embedded systems where code size and memory matter",
            "Medium arrays where a simple implementation is preferred",
        ],
        "when_not_to_use": [
            "You need a worst-case guarantee",
            "Stability is required",
            "You can just use Timsort / stdlib sort",
        ],
        "interview_note": "Usually asked as “how can you improve insertion sort?” — the answer is gapped passes. Be ready to say the complexity depends on the gap sequence.",
    },
    {
        "slug": "timsort",
        "name": "Timsort",
        "tagline": "Python's built-in sort: detect natural runs, extend short ones, and merge them with galloping.",
        "definition": """Timsort is the hybrid that powers Python's `sorted()` and `list.sort()`. It scans for ascending or strictly descending runs, reverses descending ones, and forces short runs up to a minimum length with insertion sort. The resulting runs are merged with a stack that keeps sizes balanced, using galloping search when one run is much longer.

Real data is rarely random — it usually contains ordered stretches. Timsort exploits that: O(n) on already-sorted input, O(n log n) worst case, stable, and O(n/2) worst-case auxiliary space.""",
        "python_example": """# Python already uses Timsort; these are the behaviours worth knowing.
values = [5, 1, 4, 1, 5]

print(sorted(values))                 # [1, 1, 4, 5, 5]  (new list)
values.sort()                         # in place
print(values)                         # [1, 1, 4, 5, 5]

# key= is applied once per element, then Timsort sorts the keys.
words = ["bb", "a", "ccc"]
print(sorted(words, key=len))         # ['a', 'bb', 'ccc']

# Stability: equal keys keep their original order.
pairs = [(1, "first"), (1, "second")]
print(sorted(pairs, key=lambda p: p[0]))   # [(1, 'first'), (1, 'second')]

# reverse=True is also stable: it does not simply reverse the result.
print(sorted([(1, "a"), (1, "b")], key=lambda p: p[0], reverse=True))
# [(1, 'a'), (1, 'b')]""",
        "steps": [
            ("Find a run", "Scan forward while values ascend, or strictly descend (then reverse it)."),
            ("Extend short runs", "Runs shorter than minrun (32–64) are completed with binary insertion sort."),
            ("Push onto the merge stack", "Track run lengths and merge whenever the stack invariants break."),
            ("Merge with galloping", "When one run wins repeatedly, binary-search ahead instead of comparing one by one."),
        ],
        "diagrams": [
            (
                "Natural runs are detected, not imposed",
                "Descending runs are reversed, not re-sorted.",
                _canvas(_ascii("""input:   [1 2 3 | 9 7 5 | 4 6 | 8]
runs:    [1 2 3]  [5 7 9]  [4 6]  [8]
merge:   [1 2 3 5 7 9]      [4 6 8]
result:  [1 2 3 4 5 6 7 8 9]""")),
            ),
            (
                "Already sorted input is one run",
                "One scan, zero merges — this is the O(n) best case.",
                _canvas(_cells([1, 2, 3, 4, 5, 6], hot=(0, 1, 2, 3, 4, 5)) + _note("One ascending run → nothing to merge.")),
            ),
        ],
        "complexities": [
            ("Best", "O(n)", "Input is a single ascending run.", "good"),
            ("Average", "O(n log n)", "Merges balanced runs.", "good"),
            ("Worst", "O(n log n)", "Proven bound for the merge strategy.", "good"),
            ("Space", "O(n)", "Worst case about n/2 for the merge buffer.", "mid"),
        ],
        "attributes": [
            ("Family", "Hybrid comparison sort"),
            ("Stable", "Yes"),
            ("In-place", "No"),
            ("Used by", "Python, Java (objects), Android, V8"),
        ],
        "when_to_use": [
            "Almost always in Python — `sorted()` and `list.sort()` already use it",
            "Data with existing order (logs, mostly-sorted tables)",
            "You need stability",
        ],
        "when_not_to_use": [
            "You need O(1) extra memory",
            "You are implementing a sort for a memory-tight embedded target",
        ],
        "interview_note": "You will not implement Timsort. Know that it is stable, adaptive, O(n) on sorted input, and that `key=` is evaluated once per element.",
    },
    {
        "slug": "counting-sort",
        "name": "Counting Sort",
        "tagline": "Count how often each key occurs, prefix-sum the counts, then place each value directly.",
        "definition": """Counting sort works when keys are integers in a small, known range. It counts occurrences of every key, turns those counts into starting positions with a prefix sum, then writes each value straight into its slot — no comparisons at all.

Because it never compares, it breaks the Ω(n log n) bound: O(n + k) time for n values and k possible keys. The price is that k must be small; sorting 32-bit integers would need an array of 4 billion counters.""",
        "python_example": """def counting_sort(values, max_key):
    counts = [0] * (max_key + 1)
    for value in values:
        counts[value] += 1

    for i in range(1, len(counts)):      # prefix sums -> end positions
        counts[i] += counts[i - 1]

    out = [0] * len(values)
    for value in reversed(values):       # reverse keeps it stable
        counts[value] -= 1
        out[counts[value]] = value
    return out


print(counting_sort([4, 2, 2, 8, 3, 3, 1], 8))   # [1, 2, 2, 3, 3, 4, 8]""",
        "steps": [
            ("Count", "Allocate k+1 counters and tally each value in one pass."),
            ("Prefix sum", "Replace counts with cumulative totals so each key knows its last slot."),
            ("Place", "Walk the input backwards, decrement the counter, and write the value there."),
            ("Return", "The output array is fully ordered — no comparisons were made."),
        ],
        "diagrams": [
            (
                "Tally, then turn counts into positions",
                "Prefix sums say where each value's block ends.",
                _canvas(_ascii("""values: [4 2 2 8 3 3 1]
counts:  0 1 2 3 4 5 6 7 8
         0 1 2 2 1 0 0 0 1
prefix:  0 1 3 5 6 6 6 6 7""")),
            ),
            (
                "Write each value straight into its slot",
                "Stability comes from walking the input in reverse.",
                _canvas(_cells([4, 2, 2, 8, 3, 3, 1]) + _arrow() + _cells([1, 2, 2, 3, 3, 4, 8], hot=(0, 1, 2, 3, 4, 5, 6))),
            ),
        ],
        "complexities": [
            ("Best", "O(n + k)", "One pass to count, one to place.", "good"),
            ("Average", "O(n + k)", "Independent of the data order.", "good"),
            ("Worst", "O(n + k)", "No input changes it.", "good"),
            ("Space", "O(n + k)", "Output array plus k counters.", "mid"),
        ],
        "attributes": [
            ("Family", "Non-comparison (distribution)"),
            ("Stable", "Yes, with the reverse placement pass"),
            ("In-place", "No"),
            ("Key type", "Small non-negative integers"),
        ],
        "when_to_use": [
            "Keys are small integers (ages, grades, bytes)",
            "You need linear time and can afford O(n + k) memory",
            "As the stable subroutine inside radix sort",
        ],
        "when_not_to_use": [
            "The key range is large or unbounded",
            "Keys are floats or strings",
            "Memory is tight",
        ],
        "interview_note": "The stability trick is the usual follow-up: you must place values in reverse input order (or build a running offset array) for ties to keep their order.",
    },
    {
        "slug": "radix-sort",
        "name": "Radix Sort",
        "tagline": "Sort by one digit at a time, least significant first, using a stable pass per digit.",
        "definition": """Radix sort sorts integers digit by digit. LSD (least-significant-digit) radix sort runs a stable counting sort on the units digit, then the tens, and so on; because each pass is stable, the earlier passes' ordering survives.

For n keys of d digits in base b it costs O(d(n + b)) and needs O(n + b) extra space. It is not comparison-based, so the Ω(n log n) bound does not apply — but d grows with the key size, and it only works on fixed-width keys.""",
        "python_example": """def radix_sort(values, base=10):
    if not values:
        return []
    items = values[:]
    max_value = max(items)
    exp = 1
    while max_value // exp > 0:
        items = _counting_pass(items, exp, base)
        exp *= base
    return items

def _counting_pass(items, exp, base):
    counts = [0] * base
    for value in items:
        counts[(value // exp) % base] += 1
    for i in range(1, base):
        counts[i] += counts[i - 1]

    out = [0] * len(items)
    for value in reversed(items):            # stable
        digit = (value // exp) % base
        counts[digit] -= 1
        out[counts[digit]] = value
    return out


print(radix_sort([170, 45, 75, 90, 802, 24, 2, 66]))
# [2, 24, 45, 66, 75, 90, 170, 802]""",
        "steps": [
            ("Find the largest key", "It tells you how many digit passes are needed."),
            ("Stable pass per digit", "Counting-sort the array on the current digit, from units upwards."),
            ("Shift the digit", "Multiply the divisor by the base and repeat."),
            ("Stop after the top digit", "Every key is now ordered by all digits."),
        ],
        "diagrams": [
            (
                "Three passes: units, tens, hundreds",
                "Each pass is stable, so previous passes are preserved.",
                _canvas(_ascii("""start:   [170 45 75 90 802 24 2 66]
units:   [170 90 802 2 24 45 75 66]
tens:    [802 2 24 45 66 170 75 90]
hundreds:[2 24 45 66 75 90 170 802]""")),
            ),
            (
                "Buckets per digit",
                "Ten buckets for base 10; elements are appended in order.",
                _canvas(_buckets([("0", [170, 90]), ("2", [802, 2]), ("4", [24]), ("5", [45]), ("6", [66]), ("7", [75])])),
            ),
        ],
        "complexities": [
            ("Best", "O(d(n + b))", "d digits, b buckets — linear in n for fixed-width keys.", "good"),
            ("Average", "O(d(n + b))", "Data order is irrelevant.", "good"),
            ("Worst", "O(d(n + b))", "No input degrades it.", "good"),
            ("Space", "O(n + b)", "Output array plus bucket counters.", "mid"),
        ],
        "attributes": [
            ("Family", "Non-comparison (distribution)"),
            ("Stable", "Yes — requires stable per-digit passes"),
            ("In-place", "No"),
            ("Key type", "Fixed-width integers (or fixed-length strings)"),
        ],
        "when_to_use": [
            "Large collections of fixed-width integers or IDs",
            "You need linear-ish time and O(n + b) memory is fine",
            "Sorting keys where d is small relative to log n",
        ],
        "when_not_to_use": [
            "Keys are arbitrary-precision, floats or variable-length strings",
            "n is small — the constant factors lose to stdlib sort",
            "Memory is tight",
        ],
        "interview_note": "The follow-up is always “why must each pass be stable?” — because later digits must not disturb the ordering established by earlier ones.",
    },
    {
        "slug": "bucket-sort",
        "name": "Bucket Sort",
        "tagline": "Scatter values into a fixed number of buckets by range, sort each bucket, then gather them in order.",
        "definition": """Bucket sort assumes values are roughly uniformly distributed over a known range. It splits that range into k equal-width buckets, appends each value to the bucket covering it, sorts every bucket independently, and concatenates them.

It never compares values from different buckets, so the O(n log n) comparison bound does not apply — provided the values really are spread out. If everything lands in one bucket it degrades to whatever sort runs inside that bucket, which is O(n²) for insertion sort.""",
        "python_example": """def bucket_sort(values, bucket_count=5):
    if len(values) < 2:
        return values[:]

    lo, hi = min(values), max(values)
    if lo == hi:
        return values[:]

    width = (hi - lo + 1) / bucket_count
    buckets = [[] for _ in range(bucket_count)]

    for value in values:                                  # scatter
        index = min(int((value - lo) / width), bucket_count - 1)
        buckets[index].append(value)

    out = []
    for bucket in buckets:                                # sort + gather
        out.extend(sorted(bucket))
    return out


print(bucket_sort([29, 7, 41, 15, 3, 34, 22, 18]))
# [3, 7, 15, 18, 22, 29, 34, 41]""",
        "steps": [
            ("Find the range", "Scan for min and max; equal values mean the array is already sorted."),
            ("Choose buckets", "Pick k and derive width = (max − min + 1) / k."),
            ("Scatter", "Map each value to ⌊(x − min) / width⌋ and append it to that bucket."),
            ("Sort and gather", "Sort each non-empty bucket, then concatenate 0 → k−1."),
        ],
        "diagrams": [
            (
                "Scatter into buckets by value range",
                "min = 3, max = 41, k = 5.",
                _canvas(_cells([29, 7, 41, 15, 3, 34, 22, 18], hot=(1, 4)) + _arrow() + _buckets([("0–9", [7, 3]), ("10–19", [15, 18]), ("20–29", [29, 22]), ("30–39", [34]), ("40–49", [41])])),
            ),
            (
                "Sort inside each bucket, then concatenate",
                "Buckets are already in value order.",
                _canvas(_buckets([("0–9", [3, 7]), ("10–19", [15, 18]), ("20–29", [22, 29]), ("30–39", [34]), ("40–49", [41])]) + _arrow() + _cells([3, 7, 15, 18, 22, 29, 34, 41])),
            ),
        ],
        "complexities": [
            ("Best", "O(n + k)", "One value per bucket: scatter and gather only.", "good"),
            ("Average", "O(n + k)", "Uniform distribution gives ~n/k per bucket.", "good"),
            ("Worst", "O(n²)", "Everything lands in one bucket.", "bad"),
            ("Space", "O(n + k)", "Buckets hold a copy of every value.", "mid"),
        ],
        "attributes": [
            ("Family", "Non-comparison (distribution)"),
            ("Stable", "Yes, if the per-bucket sort is stable"),
            ("In-place", "No"),
            ("Assumption", "Uniform values over a known range"),
        ],
        "when_to_use": [
            "Values are uniform over a known, bounded range",
            "Floats in [0, 1) — the textbook case",
            "n is large and O(n + k) memory is acceptable",
        ],
        "when_not_to_use": [
            "Data is clustered or heavy-tailed",
            "The range is unknown or unbounded",
            "The array is small — plain insertion sort wins",
        ],
        "interview_note": "Expect “why is this faster than merge sort?” — it sidesteps comparisons, so Ω(n log n) does not apply; the price is the distribution assumption and O(n + k) memory.",
    },
]

DATA_STRUCTURES = [
    {
        "slug": "array",
        "name": "Array (Dynamic Array)",
        "tagline": "A contiguous block of slots addressed by index arithmetic — O(1) access, O(n) insert in the middle.",
        "definition": """An array stores elements back to back in memory. Because each slot has the same size, the address of index i is `base + i * size` — that single multiplication is why random access is O(1).

A dynamic array (Python's `list`, Java's `ArrayList`, C++'s `vector`) wraps a fixed array with a length and a capacity. When it fills up it allocates a larger buffer (typically 1.5–2×) and copies everything over. That copy is O(n), but because capacity doubles, the amortised cost of appending is O(1).""",
        "python_example": """import sys

numbers = [10, 20, 30, 40]

print(numbers[2])          # 30        O(1) index
numbers.append(50)         # amortised O(1)
numbers.insert(1, 15)      # O(n) — shifts everything right
del numbers[0]             # O(n) — shifts everything left
print(numbers)             # [15, 20, 30, 40, 50]

# Capacity grows geometrically, so appends stay amortised O(1).
sizes = []
for n in range(0, 9):
    sizes.append((n, sys.getsizeof(list(range(n)))))
print(sizes)""",
        "steps": [
            ("Reserve a buffer", "A dynamic array keeps capacity ≥ length so appends do not reallocate every time."),
            ("Index arithmetic", "Element i lives at base + i × slot size, giving O(1) access."),
            ("Append", "Write at index length and increment; grow the buffer only when full."),
            ("Insert or delete in the middle", "Shift the tail by one slot — O(n) because the memory is contiguous."),
        ],
        "diagrams": [
            (
                "Indices are offsets from the base address",
                "Access is one multiply and one add.",
                _canvas(_cells([10, 20, 30, 40, 50]) + _note("index 2 → base + 2 × slot_size → 30")),
            ),
            (
                "Growth doubles capacity",
                "Copies happen rarely enough to average out to O(1) per append.",
                _canvas(_ascii("""len  cap   action
  1    1    allocate
  2    2    copy 1 -> grow
  3    4    copy 2 -> grow
  5    8    copy 4 -> grow
  9   16    copy 8 -> grow""")),
            ),
        ],
        "complexities": [
            ("Access by index", "O(1)", "Direct address arithmetic.", "good"),
            ("Search (unsorted)", "O(n)", "Must scan.", "bad"),
            ("Append", "O(1) amortised", "Geometric growth spreads the copy cost.", "good"),
            ("Insert / delete middle", "O(n)", "The tail shifts.", "bad"),
        ],
        "attributes": [
            ("Ordered", "Yes — by index"),
            ("Random access", "Yes, O(1)"),
            ("Cache locality", "Excellent"),
            ("Fixed vs dynamic", "Both (dynamic adds capacity)"),
        ],
        "when_to_use": [
            "You need index-based access or iteration in order",
            "Appends dominate and inserts in the middle are rare",
            "Cache performance matters",
        ],
        "when_not_to_use": [
            "Frequent inserts or deletes in the middle — use a linked list or deque",
            "You need O(1) membership tests — use a set or hash table",
        ],
        "interview_note": "The classic question is why `list.append` is O(1) “amortised” while `insert(0, x)` is O(n) — geometric growth versus shifting.",
    },
    {
        "slug": "linked-list",
        "name": "Linked List",
        "tagline": "Nodes holding a value and a pointer to the next node — O(1) insert/delete once you hold the node.",
        "definition": """A linked list stores each element in its own node together with a pointer to the next node (and to the previous one in a doubly linked list). There is no index arithmetic, so reaching position i costs O(n) pointer hops.

The payoff is structural surgery in O(1): given a node, inserting or removing it only rewires a couple of pointers, and nothing shifts. That makes linked lists a good fit for queues, LRU caches and anything with heavy splicing.""",
        "python_example": """class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next

class LinkedList:
    def __init__(self):
        self.head = None
        self.size = 0

    def push_front(self, value):            # O(1)
        self.head = Node(value, self.head)
        self.size += 1

    def remove(self, value):                # O(n) to find, O(1) to unlink
        prev, node = None, self.head
        while node:
            if node.value == value:
                if prev:
                    prev.next = node.next
                else:
                    self.head = node.next
                self.size -= 1
                return True
            prev, node = node, node.next
        return False

    def to_list(self):
        out, node = [], self.head
        while node:
            out.append(node.value)
            node = node.next
        return out


ll = LinkedList()
for v in [3, 2, 1]:
    ll.push_front(v)
print(ll.to_list())      # [1, 2, 3]
ll.remove(2)
print(ll.to_list())      # [1, 3]""",
        "steps": [
            ("Traverse", "Follow next pointers from the head; there is no jumping to an index."),
            ("Insert", "Point the new node at the current successor, then repoint the predecessor."),
            ("Delete", "Bypass the node by pointing its predecessor at its successor."),
            ("Track the ends", "Keep head/tail references so push and pop at either end stay O(1)."),
        ],
        "diagrams": [
            (
                "Each node points to the next",
                "The tail's next is None.",
                _canvas(_chain([1, 2, 3, 4], "head → 1 → 2 → 3 → 4 → None")),
            ),
            (
                "Deleting 2 rewires one pointer",
                "No element shifts, unlike an array.",
                _canvas(_ascii("""before: 1 -> 2 -> 3 -> 4
              ^    ^
            prev  node

after:  1 ------> 3 -> 4
        prev.next = node.next""")),
            ),
        ],
        "complexities": [
            ("Access i-th", "O(n)", "Pointer hops; no index arithmetic.", "bad"),
            ("Search", "O(n)", "Linear scan.", "bad"),
            ("Insert at head / tail", "O(1)", "Rewire one or two pointers.", "good"),
            ("Delete given node", "O(1)", "O(n) only to find it first.", "good"),
        ],
        "attributes": [
            ("Ordered", "Yes — insertion order"),
            ("Random access", "No"),
            ("Memory", "Extra pointer per node"),
            ("Cache locality", "Poor"),
        ],
        "when_to_use": [
            "Queues, deques and LRU caches (with a hash map for lookup)",
            "Frequent splicing or removal from the middle",
            "Data that is naturally a chain (parsing, adjacency lists)",
        ],
        "when_not_to_use": [
            "You need index-based access",
            "You care about cache performance — arrays win",
            "You need binary search",
        ],
        "interview_note": "Expect pointer-rewiring questions: reverse a list, detect a cycle (Floyd), find the middle (fast/slow), merge two sorted lists.",
    },
    {
        "slug": "stack",
        "name": "Stack",
        "tagline": "Last in, first out — push and pop at one end in O(1).",
        "definition": """A stack exposes `push`, `pop` and `peek`, all operating on the same end. It models nested structure: the most recent thing must be finished first.

Stacks are the engine behind function calls, undo history, expression evaluation and the iterative form of DFS and backtracking.""",
        "python_example": """stack = []

stack.append("a")      # push
stack.append("b")
stack.append("c")
print(stack[-1])       # peek -> 'c'
print(stack.pop())     # pop  -> 'c'
print(stack)           # ['a', 'b']

def is_balanced(text):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for char in text:
        if char in "([{":
            stack.append(char)
        elif char in pairs:
            if not stack or stack.pop() != pairs[char]:
                return False
    return not stack

print(is_balanced("([]{})"))   # True
print(is_balanced("([)]"))     # False""",
        "steps": [
            ("Push", "Append to the top of the structure."),
            ("Peek", "Read the top without removing it."),
            ("Pop", "Remove and return the top — the most recent element."),
            ("Empty check", "Guard pop/peek so an empty stack raises instead of returning garbage."),
        ],
        "diagrams": [
            (
                "Push and pop both happen at the top",
                "The bottom never moves.",
                _canvas(_stack(["a", "b", "c"], top_index=2) + _note("top = c")),
            ),
            (
                "Nested brackets unwind in reverse order",
                "Every closer must match the most recent opener.",
                _canvas(_ascii("""( [ ] { } )
push (   stack: (
push [   stack: ( [
pop  ]   stack: (      matches [
push {   stack: ( {
pop  }   stack: (      matches {""")),
            ),
        ],
        "complexities": [
            ("Push", "O(1)", "Append at the top.", "good"),
            ("Pop", "O(1)", "Remove the top.", "good"),
            ("Peek", "O(1)", "Read the top.", "good"),
            ("Search", "O(n)", "Stacks are not for lookup.", "bad"),
        ],
        "attributes": [
            ("Ordering", "LIFO"),
            ("Access", "Top only"),
            ("Backed by", "Dynamic array or linked list"),
        ],
        "when_to_use": [
            "Matching brackets, parsing nested syntax",
            "Undo/redo and back-tracking",
            "Iterative DFS and expression evaluation",
            "Monotonic-stack problems (next greater element)",
        ],
        "when_not_to_use": [
            "You need first-in-first-out order — use a queue",
            "You need random access or search",
        ],
        "interview_note": "The most common stack question is “valid parentheses”, followed by “implement a queue with two stacks” and monotonic-stack variants.",
    },
    {
        "slug": "queue",
        "name": "Queue",
        "tagline": "First in, first out — enqueue at the tail, dequeue at the head, both O(1).",
        "definition": """A queue adds at one end and removes from the other. It models fair ordering: whatever arrived first is served first.

The implementation detail that matters is the head: with a plain array, `pop(0)` shifts everything (O(n)). A ring buffer with head/tail indices, or `collections.deque`, gives O(1) at both ends.""",
        "python_example": """from collections import deque

queue = deque(["a", "b"])
queue.append("c")        # enqueue at the tail
print(queue.popleft())   # dequeue from the head -> 'a'
print(queue)             # deque(['b', 'c'])

# BFS is the canonical queue algorithm.
from collections import deque

def bfs(graph, start):
    seen = {start}
    queue = deque([start])
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for neighbour in graph[node]:
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append(neighbour)
    return order

print(bfs({0: [1, 2], 1: [3], 2: [3], 3: []}, 0))   # [0, 1, 2, 3]""",
        "steps": [
            ("Enqueue", "Add to the tail."),
            ("Dequeue", "Remove from the head — the oldest element."),
            ("Keep the ends cheap", "Use a ring buffer or linked nodes so neither end shifts."),
            ("Track size", "Guard dequeue on an empty queue."),
        ],
        "diagrams": [
            (
                "Add at the tail, remove from the head",
                "Unlike a stack, both ends are used.",
                _canvas(_chain(["a", "b", "c"], "head → a → b → c → tail")),
            ),
            (
                "BFS explores level by level",
                "The queue holds the frontier.",
                _canvas(_ascii("""queue: [0]
pop 0 -> push 1,2   queue: [1 2]
pop 1 -> push 3     queue: [2 3]
pop 2 -> (3 seen)   queue: [3]
pop 3               queue: []
order: 0 1 2 3""")),
            ),
        ],
        "complexities": [
            ("Enqueue", "O(1)", "Append at the tail.", "good"),
            ("Dequeue", "O(1)", "Remove at the head (deque or ring buffer).", "good"),
            ("Peek front", "O(1)", "Read the head.", "good"),
            ("Dequeue from a plain list", "O(n)", "`pop(0)` shifts every element — avoid it.", "bad"),
        ],
        "attributes": [
            ("Ordering", "FIFO"),
            ("Access", "Front only"),
            ("Backed by", "deque / ring buffer / linked list"),
        ],
        "when_to_use": [
            "BFS and level-order traversal",
            "Task scheduling and rate limiting",
            "Producer/consumer pipelines",
            "Sliding-window maximum (monotonic deque)",
        ],
        "when_not_to_use": [
            "You need LIFO order — use a stack",
            "You need priority ordering — use a heap",
        ],
        "interview_note": "Know that `list.pop(0)` is O(n) and `deque.popleft()` is O(1); that difference is a common “why is your BFS slow?” answer.",
    },
    {
        "slug": "hash-table",
        "name": "Hash Table",
        "tagline": "Hash a key to a bucket for average O(1) lookup, with collisions resolved by chaining or probing.",
        "definition": """A hash table maps keys to values by running the key through a hash function that selects a bucket. With a good hash and a bounded load factor, each bucket holds ~1 entry, so insert, lookup and delete are O(1) on average.

Collisions are unavoidable — different keys can hash to the same bucket. Chaining stores a small list per bucket; open addressing probes forward to the next free slot. Degrade the hash or overload the table and lookups drift toward O(n).""",
        "python_example": """# Python's dict is a hash table with open addressing.
counts = {}
for word in ["a", "b", "a"]:
    counts[word] = counts.get(word, 0) + 1
print(counts)            # {'a': 2, 'b': 1}

# A minimal chained table, to see the mechanics.
class HashTable:
    def __init__(self, size=8):
        self.buckets = [[] for _ in range(size)]
        self.size = size

    def _index(self, key):
        return hash(key) % self.size

    def put(self, key, value):
        bucket = self.buckets[self._index(key)]
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))

    def get(self, key, default=None):
        for k, v in self.buckets[self._index(key)]:
            if k == key:
                return v
        return default


table = HashTable()
table.put("name", "Ada")
table.put("lang", "Python")
print(table.get("name"))     # Ada
print(table.get("missing"))  # None""",
        "steps": [
            ("Hash the key", "Turn the key into an integer and reduce it modulo the bucket count."),
            ("Go to the bucket", "That index is the only place the entry can be."),
            ("Handle collisions", "Scan the chain (or probe) comparing keys with equality."),
            ("Resize when loaded", "Rehash into a larger table once the load factor crosses ~0.7."),
        ],
        "diagrams": [
            (
                "Keys hash to bucket indices",
                "Collisions share a bucket.",
                _canvas(_ascii("""key      hash % 8   bucket
"ada"       3         [3]
"bob"       0         [0]
"cy"        3         [3] -> collision""")),
            ),
            (
                "Chaining stores collisions in a small list",
                "Lookup walks only that bucket's chain.",
                _canvas(_buckets([("0", ["bob"]), ("1", []), ("2", []), ("3", ["ada", "cy"]), ("4", [])])),
            ),
        ],
        "complexities": [
            ("Insert", "O(1) average", "Hash, then append to a short chain.", "good"),
            ("Lookup", "O(1) average", "One bucket, short chain.", "good"),
            ("Delete", "O(1) average", "Find in the bucket and unlink.", "good"),
            ("Worst case", "O(n)", "Every key collides into one bucket.", "bad"),
        ],
        "attributes": [
            ("Ordered", "No (insertion order is a Python dict implementation detail)"),
            ("Keyed", "Yes"),
            ("Average cost", "O(1)"),
            ("Load factor", "Keep below ~0.7"),
        ],
        "when_to_use": [
            "Membership tests and counting (sets, frequency maps)",
            "Caching and memoisation",
            "Two-sum-style lookups that trade memory for time",
        ],
        "when_not_to_use": [
            "You need sorted iteration — use a tree or sort the keys",
            "Keys are unhashable or mutable",
            "You need worst-case guarantees (adversarial keys)",
        ],
        "interview_note": "Expect “how do you handle collisions?” and “what happens at high load factor?” — chaining vs open addressing, and rehashing.",
    },
    {
        "slug": "binary-search-tree",
        "name": "Binary Search Tree",
        "tagline": "An ordered binary tree where left < node < right, giving O(log n) search when balanced.",
        "definition": """A binary search tree keeps the invariant that every value in a node's left subtree is smaller and every value in its right subtree is larger. Searching compares at each level and discards half the tree, so a balanced BST gives O(log n) search, insert and delete.

The catch is balance: inserting sorted values creates a chain, and the tree degrades to a linked list with O(n) operations. Self-balancing variants (AVL, red-black) maintain height O(log n) with rotations — that is what `sortedcontainers`, Java's `TreeMap` and C++'s `std::map` use.""",
        "python_example": """class Node:
    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None

class BST:
    def __init__(self):
        self.root = None

    def insert(self, value):
        self.root = self._insert(self.root, value)

    def _insert(self, node, value):
        if node is None:
            return Node(value)
        if value < node.value:
            node.left = self._insert(node.left, value)
        elif value > node.value:
            node.right = self._insert(node.right, value)
        return node                      # duplicates are ignored

    def contains(self, value):
        node = self.root
        while node:
            if value == node.value:
                return True
            node = node.left if value < node.value else node.right
        return False

    def inorder(self):
        out, stack, node = [], [], self.root
        while stack or node:
            while node:
                stack.append(node)
                node = node.left
            node = stack.pop()
            out.append(node.value)
            node = node.right
        return out


tree = BST()
for v in [8, 3, 10, 1, 6, 14]:
    tree.insert(v)
print(tree.inorder())        # [1, 3, 6, 8, 10, 14] — sorted
print(tree.contains(6))      # True""",
        "steps": [
            ("Compare at the root", "Equal → found. Smaller → go left. Larger → go right."),
            ("Descend", "Each comparison discards one subtree, so the work is the tree height."),
            ("Insert at a leaf", "Follow the same path and attach the new node where the pointer is None."),
            ("Keep it balanced", "Rotate (AVL/red-black) when a subtree grows too tall, or the O(log n) promise breaks."),
        ],
        "diagrams": [
            (
                "Ordered invariant: left < node < right",
                "In-order traversal yields sorted output.",
                _canvas(_ascii("""        8
      /   \\
     3     10
    / \\      \\
   1   6      14

inorder: 1 3 6 8 10 14""")),
            ),
            (
                "Searching 6: two comparisons",
                "8 → left to 3 → right to 6.",
                _canvas(_ascii("""        8         6 < 8  go left
      /   \\
     3     10     6 > 3  go right
    / \\
   1   6          6 == 6 found""")),
            ),
        ],
        "complexities": [
            ("Search", "O(log n) average", "Height of a balanced tree.", "good"),
            ("Insert", "O(log n) average", "Descend, then attach a leaf.", "good"),
            ("Delete", "O(log n) average", "Replace with successor/predecessor.", "good"),
            ("Worst case", "O(n)", "Sorted inserts create a chain.", "bad"),
        ],
        "attributes": [
            ("Ordered", "Yes — in-order traversal is sorted"),
            ("Balanced", "Only in AVL / red-black variants"),
            ("Duplicates", "Usually disallowed or counted"),
        ],
        "when_to_use": [
            "You need ordered iteration plus fast lookup",
            "Range queries (values between a and b)",
            "Predecessor/successor queries",
        ],
        "when_not_to_use": [
            "You only need exact-key lookup — a hash table is simpler and faster",
            "Data arrives sorted and you cannot rebalance",
        ],
        "interview_note": "The two follow-ups are “why can it degrade to O(n)?” and “validate that this tree is a BST” — the latter needs min/max bounds, not just parent comparisons.",
    },
    {
        "slug": "heap",
        "name": "Heap (Priority Queue)",
        "tagline": "A complete binary tree stored in an array, keeping the smallest (or largest) element at the root.",
        "definition": """A heap is a complete binary tree with the heap property: every parent is ≤ its children (min-heap) or ≥ them (max-heap). Completeness means it can live in a flat array with no pointers — children of index i are 2i+1 and 2i+2.

A heap is not sorted; it only guarantees the root is the extreme value. That is enough for a priority queue: peek in O(1), push and pop in O(log n), and building from an existing array in O(n).""",
        "python_example": """import heapq

# Python's heapq is a min-heap on a plain list.
numbers = [5, 1, 8, 3]
heapq.heapify(numbers)          # O(n) build
print(numbers[0])               # 1  -> peek
heapq.heappush(numbers, 0)      # O(log n)
print(heapq.heappop(numbers))   # 0  -> smallest

# Top-k largest values: keep a size-k min-heap.
def top_k(values, k):
    heap = []
    for value in values:
        heapq.heappush(heap, value)
        if len(heap) > k:
            heapq.heappop(heap)
    return sorted(heap, reverse=True)

print(top_k([9, 4, 7, 1, 8, 2], 3))   # [9, 8, 7]

# Max-heap: negate the values.
max_heap = [-v for v in [9, 4, 7]]
heapq.heapify(max_heap)
print(-heapq.heappop(max_heap))        # 9""",
        "steps": [
            ("Store as an array", "Level order, no pointers: children of i are 2i+1 and 2i+2."),
            ("Sift up on push", "Append at the end, then swap with the parent while the order is violated."),
            ("Sift down on pop", "Move the last element to the root and swap down with the smaller child."),
            ("Build in O(n)", "Sift down every internal node from the bottom up."),
        ],
        "diagrams": [
            (
                "A heap is an array read as a tree",
                "Index arithmetic replaces pointers.",
                _canvas(_ascii("""            1
          /   \\
         3     5
        / \\
       8   4

array: [1, 3, 5, 8, 4]""")),
            ),
            (
                "Push 0: sift up to the root",
                "Each swap moves it one level closer.",
                _canvas(_cells([1, 3, 5, 8, 4, 0], hot=(5,)) + _arrow() + _cells([1, 3, 0, 8, 4, 5], hot=(2,)) + _arrow() + _cells([0, 3, 1, 8, 4, 5], hot=(0,))),
            ),
        ],
        "complexities": [
            ("Peek", "O(1)", "The extreme value is the root.", "good"),
            ("Push", "O(log n)", "At most one sift up the height.", "good"),
            ("Pop", "O(log n)", "Sift the new root down.", "good"),
            ("Build from array", "O(n)", "Bottom-up heapify, not n log n.", "good"),
        ],
        "attributes": [
            ("Ordering", "Partial — root is the extreme"),
            ("Structure", "Complete binary tree, array-backed"),
            ("Stable", "No"),
            ("Python", "heapq (min-heap)"),
        ],
        "when_to_use": [
            "Repeatedly need the min/max while data changes (schedulers, Dijkstra)",
            "Top-k / k-th largest problems",
            "Merging k sorted streams",
        ],
        "when_not_to_use": [
            "You need fully sorted order — sort instead",
            "You need arbitrary element lookup — use a tree or hash map",
        ],
        "interview_note": "Know that heapify is O(n), that heapq is min-only (negate for max), and that Dijkstra's priority queue is a heap.",
    },
    {
        "slug": "trie",
        "name": "Trie (Prefix Tree)",
        "tagline": "A tree of characters where each root-to-node path spells a prefix — O(m) insert and search for words of length m.",
        "definition": """A trie stores strings by sharing prefixes: each node represents one character, and the path from the root spells a prefix. A flag on the node marks the end of a stored word.

Lookup costs O(m) in the word length, independent of how many words are stored. That shared structure makes tries the natural choice for autocomplete, spell-check and prefix counting — but they consume a lot of memory, since each node may hold a whole alphabet of children.""",
        "python_example": """class TrieNode:
    __slots__ = ("children", "is_word")

    def __init__(self):
        self.children = {}
        self.is_word = False

class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word):
        node = self.root
        for char in word:
            node = node.children.setdefault(char, TrieNode())
        node.is_word = True

    def search(self, word):
        node = self._walk(word)
        return node is not None and node.is_word

    def starts_with(self, prefix):
        return self._walk(prefix) is not None

    def _walk(self, text):
        node = self.root
        for char in text:
            node = node.children.get(char)
            if node is None:
                return None
        return node


trie = Trie()
for word in ["cat", "car", "card"]:
    trie.insert(word)

print(trie.search("car"))         # True
print(trie.search("ca"))          # False — prefix, not a word
print(trie.starts_with("ca"))     # True""",
        "steps": [
            ("Walk the prefix", "Follow one child per character from the root."),
            ("Create missing nodes", "On insert, add a child node whenever the path breaks."),
            ("Mark word ends", "Set is_word on the final node so prefixes differ from words."),
            ("Read results", "Search needs the flag; prefix search only needs the path to exist."),
        ],
        "diagrams": [
            (
                "Shared prefixes share nodes",
                "cat, car and card overlap after 'ca'.",
                _canvas(_ascii("""        (root)
          |
          c
          |
          a
         / \\
        t   r
        *   *-d
            (car*) (card*)

* = end of a stored word""")),
            ),
            (
                "Lookup cost follows the word, not the dictionary",
                "Two words with the same prefix reuse the same nodes.",
                _canvas(_chain(["c", "a", "r"], "search 'car' → 3 steps, regardless of how many words exist")),
            ),
        ],
        "complexities": [
            ("Insert", "O(m)", "One node per character.", "good"),
            ("Search", "O(m)", "Independent of the number of words.", "good"),
            ("Prefix search", "O(m)", "Just walk the prefix.", "good"),
            ("Space", "O(total characters)", "Can be large — dictionaries of child maps.", "bad"),
        ],
        "attributes": [
            ("Ordered", "Yes — lexicographic by structure"),
            ("Keyed by", "String prefix"),
            ("Memory", "High per node"),
        ],
        "when_to_use": [
            "Autocomplete and prefix suggestions",
            "Spell-check and word games (Boggle, word search)",
            "Counting or grouping strings by prefix",
            "Bitwise tries for maximum XOR problems",
        ],
        "when_not_to_use": [
            "You only need exact-match lookup — a hash set is smaller and faster",
            "Strings are very long and memory is tight",
        ],
        "interview_note": "Expect “implement autocomplete” or “design a word dictionary”. Mention the memory trade-off and that a compressed trie (radix tree) fixes it.",
    },
    {
        "slug": "graph",
        "name": "Graph",
        "tagline": "Vertices joined by edges — the model behind networks, dependencies and grids; stored as adjacency lists or matrices.",
        "definition": """A graph is a set of vertices and the edges between them. Edges can be directed or undirected, weighted or unweighted, and a graph may contain cycles.

The storage choice drives the cost: an adjacency list costs O(V + E) space and iterates neighbours efficiently, while an adjacency matrix costs O(V²) but answers “is there an edge?” in O(1). Traversal — BFS and DFS — is O(V + E) either way and underpins almost every graph algorithm.""",
        "python_example": """from collections import deque

graph = {
    0: [1, 2],
    1: [0, 3],
    2: [0, 3],
    3: [1, 2],
}

def bfs(start):
    seen = {start}
    queue = deque([start])
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for neighbour in graph[node]:
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append(neighbour)
    return order

def dfs(start):
    seen, order = set(), []

    def visit(node):
        seen.add(node)
        order.append(node)
        for neighbour in graph[node]:
            if neighbour not in seen:
                visit(neighbour)

    visit(start)
    return order

print(bfs(0))   # [0, 1, 2, 3]
print(dfs(0))   # [0, 1, 3, 2]""",
        "steps": [
            ("Represent it", "Adjacency list for sparse graphs, matrix for dense ones."),
            ("Pick a traversal", "BFS for shortest unweighted paths and levels; DFS for connectivity and cycles."),
            ("Track visited", "A set or boolean array stops infinite loops on cycles."),
            ("Choose the algorithm", "Dijkstra for weighted shortest paths, topological sort for dependencies, union-find for components."),
        ],
        "diagrams": [
            (
                "One graph, two representations",
                "Lists scale with edges; matrices scale with vertices².",
                _canvas(_ascii("""      0 --- 1
      |     |
      2 --- 3

adjacency list            adjacency matrix
0: [1, 2]                 0 1 1 0
1: [0, 3]                 1 0 0 1
2: [0, 3]                 1 0 0 1
3: [1, 2]                 0 1 1 0""")),
            ),
            (
                "BFS explores in rings",
                "The queue holds the current frontier.",
                _canvas(_ascii("""start 0 -> visit 1, 2 -> visit 3
order: 0 1 2 3
distance from 0: [0, 1, 1, 2]""")),
            ),
        ],
        "complexities": [
            ("BFS / DFS", "O(V + E)", "Every vertex and edge once (adjacency list).", "good"),
            ("Space (adjacency list)", "O(V + E)", "Neighbours only.", "good"),
            ("Space (matrix)", "O(V²)", "Dense storage, even for sparse graphs.", "bad"),
            ("Edge lookup (matrix)", "O(1)", "Direct index into the row.", "good"),
        ],
        "attributes": [
            ("Directed / undirected", "Both"),
            ("Weighted", "Optional"),
            ("Storage", "Adjacency list (sparse) or matrix (dense)"),
        ],
        "when_to_use": [
            "Networks, dependencies, social connections",
            "Grids (cells are vertices, moves are edges)",
            "Shortest paths, connectivity, scheduling",
        ],
        "when_not_to_use": [
            "The data is genuinely a tree or list — a graph model is overkill",
            "You only need key lookup — use a hash table",
        ],
        "interview_note": "Almost every graph question reduces to choosing BFS vs DFS vs Dijkstra and handling visited state correctly. Say the complexity as O(V + E).",
    },
]


# ---------------------------------------------------------------------------
# Seeding
# ---------------------------------------------------------------------------

def _build_children(algorithm: Algorithm, spec: dict):
    algorithm.steps = [
        AlgorithmStep(position=i, title=title, detail=detail)
        for i, (title, detail) in enumerate(spec["steps"])
    ]
    algorithm.diagrams = [
        AlgorithmDiagram(position=i, title=title, caption=caption, html=markup)
        for i, (title, caption, markup) in enumerate(spec["diagrams"])
    ]
    algorithm.complexities = [
        AlgorithmComplexity(position=i, label=label, value=value, note=note, tone=tone)
        for i, (label, value, note, tone) in enumerate(spec["complexities"])
    ]
    algorithm.attributes = [
        AlgorithmAttribute(position=i, label=label, value=value)
        for i, (label, value) in enumerate(spec["attributes"])
    ]


def seed(dry_run: bool = False) -> None:
    app = create_app()
    with app.app_context():
        categories = {}
        for index, spec in enumerate(CATEGORIES):
            category = AlgorithmCategory.query.filter_by(slug=spec["slug"]).first()
            if category is None:
                category = AlgorithmCategory(slug=spec["slug"])
                db.session.add(category)
            category.title = spec["title"]
            category.description = spec["description"]
            category.sort_order = spec["sort_order"]
            categories[spec["slug"]] = category

        db.session.flush()

        created = updated = 0
        for category_slug, entries in (("sorting", SORTING), ("data-structures", DATA_STRUCTURES)):
            category = categories[category_slug]
            for index, spec in enumerate(entries):
                algorithm = Algorithm.query.filter_by(slug=spec["slug"]).first()
                if algorithm is None:
                    algorithm = Algorithm(slug=spec["slug"])
                    db.session.add(algorithm)
                    created += 1
                else:
                    updated += 1

                algorithm.category_id = category.id
                algorithm.name = spec["name"]
                algorithm.tagline = spec["tagline"]
                algorithm.definition = spec["definition"]
                algorithm.python_example = spec["python_example"]
                algorithm.when_to_use = spec["when_to_use"]
                algorithm.when_not_to_use = spec["when_not_to_use"]
                algorithm.interview_note = spec.get("interview_note")
                algorithm.video_url = spec.get("video_url")
                algorithm.video_title = spec.get("video_title")
                algorithm.sort_order = index
                algorithm.is_published = True
                _build_children(algorithm, spec)

        if dry_run:
            db.session.rollback()
            print(f"dry run: would create {created}, update {updated}")
            return

        db.session.commit()
        print(f"seeded: {created} created, {updated} updated")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    seed(dry_run=args.dry_run)
    sys.exit(0)
