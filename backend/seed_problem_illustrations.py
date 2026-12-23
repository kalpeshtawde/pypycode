#!/usr/bin/env python3
"""Attach an HTML diagram to problems that benefit from a picture.

Idempotent: each slug's illustration is overwritten. Problems without an
entry are left untouched (illustration stays NULL), so this can grow in
batches.

Usage (inside the api container):
    python seed_problem_illustrations.py
"""
import html
import sys

from app import create_app, db
from app.models import Problem


# ---------------------------------------------------------------------------
# Helpers — markup uses the .dg-* classes already defined in index.css
# ---------------------------------------------------------------------------

def _canvas(inner: str) -> str:
    return f'<div class="dg-canvas">{inner}</div>'


def _note(text: str) -> str:
    return f'<div class="dg-note">{text}</div>'


def _ascii(art: str, note: str | None = None) -> str:
    body = f'<pre class="dg-ascii">{html.escape(art.strip(chr(10)))}</pre>'
    return body + (_note(note) if note else "")


def _cells(values, hot=()) -> str:
    hot = set(hot)
    parts = [
        f'<span class="dg-cell{" hot" if (i in hot or v in hot) else ""}">{html.escape(str(v))}</span>'
        for i, v in enumerate(values)
    ]
    return f'<div class="dg-cells">{"".join(parts)}</div>'


def _grid(rows, hot=(), note: str | None = None) -> str:
    hot = set(hot)
    lines = []
    for r, row in enumerate(rows):
        cells = "".join(
            f'<span class="dg-cell{" hot" if (r, c) in hot else ""}">{html.escape(str(v))}</span>'
            for c, v in enumerate(row)
        )
        lines.append(f'<div class="dg-cells">{cells}</div>')
    body = f'<div class="dg-stack" style="align-items:flex-start">{"".join(lines)}</div>'
    return body + (_note(note) if note else "")


def _chain(nodes, note: str | None = None) -> str:
    parts = []
    for index, node in enumerate(nodes):
        parts.append(f'<span class="dg-node">{html.escape(str(node))}</span>')
        if index != len(nodes) - 1:
            parts.append('<span class="dg-link">→</span>')
    return f'<div class="dg-chain">{"".join(parts)}</div>' + (_note(note) if note else "")


# ---------------------------------------------------------------------------
# Illustrations
# ---------------------------------------------------------------------------

ILLUSTRATIONS = {
    "lowest-common-ancestor": _canvas(
        _ascii("""            3
          /   \\
         5     1
        / \\   / \\
       6   2 0   8
          / \\
         7   4""")
        + _note("LCA(5, 1) = 3   (their paths split at the root)")
        + _note("LCA(5, 4) = 5   (5 is an ancestor of 4)")
    ),

    "invert-binary-tree": _canvas(
        _ascii("""before            after
    4                4
   / \\              / \\
  2   7    -->     7   2
 / \\ / \\          / \\ / \\
1  3 6  9        9  6 3  1""")
        + _note("Mirror every node: left and right children swap, at every level.")
    ),

    "depth-of-forest": _canvas(
        _ascii("""        1        depth 1
       / \\
      2   3      depth 2
     /     \\
    4       5    depth 3
   /
  6              depth 4

answer = 4""")
    ),

    "tree-level-snapshot": _canvas(
        _ascii("""        3
       / \\
      9  20
         / \\
        15  7

level 0: [3]
level 1: [9, 20]
level 2: [15, 7]""")
    ),

    "bst-validator": _canvas(
        _ascii("""valid                  invalid
    2                      5
   / \\                    / \\
  1   3                  1   4
                            / \\
                           3   6

every left < node < right   3 sits right of 5 but is smaller""")
    ),

    "number-of-islands": _canvas(
        _grid([
            ["1", "1", "0", "0", "0"],
            ["1", "1", "0", "0", "1"],
            ["0", "0", "1", "0", "1"],
            ["0", "0", "0", "1", "1"],
        ], hot=[(0, 0), (0, 1), (1, 0), (1, 1), (2, 2), (1, 4), (2, 4), (3, 3), (3, 4)])
        + _note("Connected 1s (up/down/left/right) form one island → 3 islands here.")
    ),

    "flood-fill-paint": _canvas(
        _ascii("""before              after (sr=1, sc=1, color=2)
1 1 1               2 2 2
1 1 0      -->      2 2 0
1 0 1               2 0 1""")
        + _note("Only the region connected to the start pixel changes; the isolated 1 stays.")
    ),

    "spiral-matrix-scan": _canvas(
        _ascii(""" 1 →  2 →  3 →  4
                  ↓
 5 →  6 →  7    8
 ↑         ↓    ↓
 9   10 ← 11   12
                  ↓
13 ← 14 ← 15 ← 16

visit order: 1 2 3 4 8 12 16 15 14 13 9 5 6 7 11 10""")
    ),

    "two-sum-hash": _canvas(
        _cells([2, 7, 11, 15], hot=(0, 1))
        + _note("target = 9  →  2 + 7 = 9  →  return [0, 1]")
        + _note("One pass: for each value, look up (target − value) in a hash map.")
    ),

    "trapping-rain-water": _canvas(
        _ascii("""height = [0,1,0,2,1,0,1,3,2,1,2,1]

        █
    █ ~ ~ █ ~ █
█ ~ █ ~ ██ ~ ██ ~ ██
0 1 0 2 1 0 1 3 2 1 2 1

water trapped between the bars = 6""")
        + _note("Each column holds min(tallest left, tallest right) − its own height.")
    ),

    "max-area-container": _canvas(
        _ascii("""height = [1,8,6,2,5,4,8,3,7]
L                       R

        █               █
        █   █       █   █
    █   █   █   █   █   █   █
█   █   █   █   █   █   █   █

width = R - L, area = min(h[L], h[R]) * width""")
        + _note("Move the pointer at the shorter wall inward — the taller one can only get worse.")
    ),

    "merge-intervals": _canvas(
        _ascii("""input:   [1,3] [2,6] [8,10] [15,18]
merged:  [1,6]       [8,10] [15,18]

 1---3
   2------6     ->   1------6
            8--10        8--10
                    15---18""")
    ),

    "network-delay-time": _canvas(
        _ascii("""times = [[2,1,1],[2,3,1],[3,4,1]], n = 4, k = 2

        1 <--1-- 2
                 |
                 1
                 v
        4 <--1-- 3

distances from 2:  1:1  3:1  4:2   -> max = 2""")
    ),

    "shortest-distances-from-source": _canvas(
        _ascii("""edges = [[0,1,2],[1,2,3],[0,3,10]], src = 0

   0 --2--> 1 --3--> 2
    \\
     \\--10--------> 3

result: [0, 2, 5, 10]   (-1 for unreachable)""")
    ),

    "flip-the-chain": _canvas(
        _chain([1, 2, 3, 4, 5], "before: 1 → 2 → 3 → 4 → 5")
        + _note("after: 5 → 4 → 3 → 2 → 1")
        + _note("Rewire next pointers while walking; keep prev, current and next.")
    ),

    "detect-cycle-list": _canvas(
        _ascii("""1 -> 2 -> 3 -> 4
          ^         |
          |_________|

Floyd: slow moves 1 step, fast moves 2 — they meet inside the cycle.""")
    ),

    "merge-two-rails": _canvas(
        _ascii("""list a: 1 -> 3 -> 5
list b: 2 -> 4 -> 6

merged: 1 -> 2 -> 3 -> 4 -> 5 -> 6

compare the heads, take the smaller, advance that list.""")
    ),

    "sort-colors-flag": _canvas(
        _cells([2, 0, 2, 1, 1, 0])
        + _note("sort in place into 0s, 1s, 2s")
        + _cells([0, 0, 1, 1, 2, 2])
        + _note("Dutch flag: low | mid | high — swap into the right region in one pass.")
    ),

    "move-zeros-end": _canvas(
        _cells([0, 1, 0, 3, 12])
        + _note("move zeroes to the end, keep the order of the rest")
        + _cells([1, 3, 12, 0, 0])
        + _note("Two pointers: write index for non-zeroes, then fill the rest with 0.")
    ),

    "matrix-transpose": _canvas(
        _ascii(""" 1 2 3        1 4
 4 5 6   -->  2 5
              3 6

rows become columns: out[j][i] = in[i][j]""")
    ),
    # ---------------------------------------------------------------- DP batch
    "climbing-stairs": _canvas(
        _ascii("""steps:  1  2  3  4  5
ways:   1  2  3  5  8

ways(n) = ways(n-1) + ways(n-2)
last step was 1 step (from n-1) or 2 steps (from n-2)""")
        + _note("n = 5 → 8 distinct ways.")
    ),

    "fibonacci-sequence": _canvas(
        _ascii("""n:    0  1  2  3  4  5  6   7   8
fib:  0  1  1  2  3  5  8  13  21

fib(6) = fib(5) + fib(4) = 5 + 3 = 8
keep only the last two values → O(1) space""")
    ),

    "max-subarray-kadane": _canvas(
        _cells([-2, 1, -3, 4, -1, 2, 1, -5, 4], hot=(3, 4, 5, 6))
        + _note("best contiguous run: 4 + (-1) + 2 + 1 = 6")
        + _note("Kadane: running = max(x, running + x); best = max(best, running).")
    ),

    "coin-change": _canvas(
        _ascii("""coins = [1, 2, 5]      amount = 11
dp:    0  1  1  2  2  1  2  2  3  3  2  3
       ^                             ^
     amount 0                    amount 11 -> 3

5 + 5 + 1 = 11   (greedy also works here, but not in general)""")
    ),

    "count-paths-obstacles": _canvas(
        _ascii("""grid (X = obstacle)      paths reaching each cell
S . .                    1  1  1
. X .          -->       1  0  1
. . E                    1  1  2

each cell = paths from above + paths from the left
blocked cells contribute 0""")
    ),

    "unique-paths-grid": _canvas(
        _ascii("""3 x 3 grid, move right or down only

1  1  1
1  2  3
1  3  6   <- bottom-right = 6 routes

cell = above + left, first row/column are all 1""")
    ),

    "min-cost-path": _canvas(
        _ascii("""cost grid              cheapest route
1  3  1                1 - 3 - 1
1  5  1                  |       |
4  2  1                 1   5   1
                        |       |
                        4 - 2 - 1

1 + 3 + 1 + 1 + 1 = 7""")
        + _note("dp[r][c] = cost + min(dp from above, dp from the left).")
    ),

    "house-robbery-streak": _canvas(
        _ascii("""houses:  2  7  9  3  1

take 2, skip 7, take 9, skip 3, take 1  -> 12
(taking adjacent houses trips the alarm)

dp[i] = max(dp[i-1], dp[i-2] + value[i])""")
    ),

    "longest-common-subsequence": _canvas(
        _ascii("""s1:  A B C B D A B
s2:  B D C A B A

matched:   B   C   B A     length 4
           (order preserved, gaps allowed)

grid[i][j] = 1 + grid[i-1][j-1]   if chars match
           = max(grid[i-1][j], grid[i][j-1])  otherwise""")
    ),

    "longest-increasing-subsequence": _canvas(
        _cells([10, 9, 2, 5, 3, 7, 101, 18], hot=(2, 4, 5, 6))
        + _note("2 → 3 → 7 → 101 gives length 4 (values must strictly increase, order preserved).")
        + _note("Subsequence, not subarray: skipped elements are allowed.")
    ),

    "longest-palindromic-substring": _canvas(
        _ascii("""s = "babad"

expand around each centre:
  centre 'a' (index 1)  ->  b a b   length 3
  centre 'b' (index 2)  ->  a b a   length 3

answer: "bab" (or "aba") — both length 3""")
    ),

    "edit-distance": _canvas(
        _ascii("""horse -> ros

      ""  r  o  s
  ""   0  1  2  3
  h    1  1  2  3
  o    2  2  1  2
  r    3  2  2  2
  s    4  3  3  2
  e    5  4  4  3

delete h, replace o->o? no: horse -> rorse (del h) -> rose (del r) -> ros (del e) = 3""")
    ),

    "partition-equal-subset-sum": _canvas(
        _cells([1, 5, 11, 5])
        + _note("total = 22, so each side must reach 11")
        + _cells([11], hot=(0,))
        + _note("11  vs  1 + 5 + 5 = 11  →  True")
    ),

    "jump-game-min-jumps": _canvas(
        _ascii("""nums = [2, 3, 1, 1, 4]
index:   0  1  2  3  4

0 -> 1 (jump 1, range 2)
1 -> 4 (jump 3, reaches the end)

minimum jumps = 2""")
    ),

    "word-break-check": _canvas(
        _ascii("""s = "leetcode"     dict = [leet, code]

leet | code
 ^^^^^  ^^^^
both pieces are dictionary words -> True

dp[i] = True if some dp[j] and s[j:i] is a word""")
    ),

    "decode-ways": _canvas(
        _ascii("""s = "226"      A=1 ... Z=26

2 2 6    -> B B F
22 6     -> V F
2 26     -> B Z

3 ways

dp[i] = dp[i-1] (if s[i] != '0')
      + dp[i-2] (if 10 <= s[i-1:i] <= 26)""")
    ),

    "min-cost-tickets": _canvas(
        _ascii("""days  = [1, 4, 6, 7, 8, 20]
costs = [2 (1-day), 7 (7-day), 15 (30-day)]

1-day pass on day 1                 $2   covers day 1
7-day pass on day 4  covers 4..10   $7   covers 4, 6, 7, 8
1-day pass on day 20                $2   covers day 20
                                    ---
total                              $11""")
        + _note("dp[i] = min over the three passes of cost + dp[next uncovered day].")
    ),

    "bank-vault-robbery": _canvas(
        _ascii("""capacity = 5
items (weight, value): (2,3) (3,4) (4,5)

dp over capacity:
capacity: 0  1  2  3  4  5
best:     0  0  3  4  5  7

take (2,3) + (3,4) = weight 5, value 7""")
        + _note("0/1 knapsack: each item taken at most once; iterate capacity downwards.")
    ),

    "stone-game-dp": _canvas(
        _ascii("""piles = [5, 3, 4, 5]

Alex takes 5 (left)   Lee takes 5 (right)
Alex takes 4          Lee takes 3

Alex 9? no -> 5 + 4 = 9,  Lee 3 + 5 = 8  -> Alex wins

dp[i][j] = max(piles[i] + sum(i+1..j) - dp[i+1][j],
               piles[j] + sum(i..j-1) - dp[i][j-1])""")
    ),

    "binary-tree-maximum-path-sum": _canvas(
        _ascii("""        -10
        /  \\
       9    20
           /  \\
          15   7

best path: 15 -> 20 -> 7 = 42
(a path bends at most once; it does not have to reach the root)""")
    ),
}


def seed() -> None:
    app = create_app()
    with app.app_context():
        updated = 0
        missing = []
        for slug, markup in ILLUSTRATIONS.items():
            problem = Problem.query.filter_by(slug=slug).first()
            if problem is None:
                missing.append(slug)
                continue
            problem.illustration = markup
            updated += 1
        db.session.commit()
        print(f"illustrations set: {updated}")
        if missing:
            print(f"missing slugs: {', '.join(missing)}")


if __name__ == "__main__":
    seed()
    sys.exit(0)
