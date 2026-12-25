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
    # ------------------------------------------------------- strings & stacks
    "anagram-detective": _canvas(
        _ascii("""s = "listen"      t = "silent"

sorted(s):  e i l n s t
sorted(t):  e i l n s t      -> same letters, same counts -> True""")
        + _note("An anagram uses every character exactly as often, in any order.")
    ),

    "backspace-string-compare": _canvas(
        _ascii("""'#' erases the character before it

S = "ab#c"  ->  a b  ->  "ac"
T = "ad#c"  ->  a d  ->  "ac"

equal after typing -> True""")
    ),

    "bracket-harmony": _canvas(
        _ascii("""push openers, pop on closers

"()[{}]"            "(]"
 push (              push (
 push [              closer ] needs [ but top is (
 push {              -> False
 pop } pop ] pop )

stack empty at the end -> True""")
    ),

    "count-characters-frequency": _canvas(
        _ascii("""s = "hello"

h: 1
e: 1
l: 2
o: 1

{"h": 1, "e": 1, "l": 2, "o": 1}""")
    ),

    "excel-column-number": _canvas(
        _ascii("""A = 1 ... Z = 26       (base 26, but no zero digit)

AA = 1*26 + 1  = 27
AB = 1*26 + 2  = 28
ZY = 26*26+25  = 701

value = value * 26 + (char - 'A' + 1)""")
    ),

    "first-non-repeating-char": _canvas(
        _ascii("""s = "leetcode"

l:1  e:3  t:1  c:1  o:1  d:1

first character with count 1 -> 'l' at index 0""")
    ),

    "isomorphic-strings": _canvas(
        _ascii(""""egg" -> "add"        "foo" -> "bar"

e -> a                f -> b
g -> d                o -> a
g -> d  (same)        o -> r  (conflict!)

consistent -> True    inconsistent -> False

one-to-one: a character cannot map to two different letters""")
    ),

    "longest-common-prefix": _canvas(
        _ascii("""["flower", "flow", "flight"]

f l o w e r
f l o w
f l i g h t
^ ^ ^
      ^ mismatch at index 2

common prefix = "fl\"""")
    ),

    "longest-palindrome-build": _canvas(
        _ascii("""s = "abccccdd"     counts: a1 b1 c4 d2

use pairs:   c -> 2 pairs, d -> 1 pair
one odd char can sit in the middle

2*2 + 2*1 + 1 = 7

"dccaccd" is a valid answer""")
    ),

    "min-stack-design": _canvas(
        _ascii("""push 5   stack [5]        min 5
push 3   stack [5,3]      min 3
push 7   stack [5,3,7]    min 3
pop      stack [5,3]      min 3
pop      stack [5]        min 5

every operation must be O(1) -> keep a parallel min-stack""")
    ),

    "next-greater-element": _canvas(
        _ascii("""nums2 = [1, 3, 4, 2]

1 -> 3     first greater to the right
3 -> 4
4 -> -1    nothing greater to the right
2 -> -1

monotonic stack: pop while the current value is greater""")
    ),

    "queue-using-stacks": _canvas(
        _ascii("""push 1,2,3      in: [1,2,3]      out: []

pop -> out is empty, so pour in into out
       in: []           out: [3,2,1]
       pop -> 1        (FIFO order)

amortised O(1): each element moves at most once""")
    ),

    "reverse-string-inplace": _canvas(
        _cells(["h", "e", "l", "l", "o"], hot=(0, 4))
        + _note("swap the ends, move both pointers inward")
        + _cells(["o", "l", "l", "e", "h"])
        + _note("no extra array: O(1) space, O(n) swaps.")
    ),

    "roman-decoder": _canvas(
        _ascii("""XII      = 10 + 1 + 1        = 12
IV       = 5 - 1             = 4
MCMXCIV  = 1000 + 900 + 90 + 4 = 1994

smaller symbol BEFORE a larger one subtracts (IV, IX, XL, XC, CD, CM)""")
    ),

    "string-compression": _canvas(
        _ascii(""""aabcccdddd"

a a | b | c c c | d d d d
2     1     3        4

"a2b1c3d4\"""")
        + _note("If the compressed form is not shorter, return the original.")
    ),

    "valid-palindrome-ii": _canvas(
        _ascii("""s = "abca"

a b c a
^     ^   a == a -> move in
  ^ ^     b != c -> try skipping one side

skip b -> "aca"   palindrome -> True""")
    ),

    "evaluate-rpn": _canvas(
        _ascii("""["2", "1", "+", "3", "*"]

2   push 2
1   push 1
+   pop 1, 2 -> 3   push 3
3   push 3
*   pop 3, 3 -> 9   push 9

result = 9""")
    ),

    "daily-temperatures-wait": _canvas(
        _cells([73, 74, 75, 71, 69, 72, 76, 73])
        + _note("waits:  1  1  4  2  1  1  0  0")
        + _note("monotonic stack of indices still waiting for a warmer day.")
    ),

    "longest-substring-k-distinct": _canvas(
        _ascii("""s = "eceba"      k = 2

e c e | b   -> "ece" has 2 distinct, length 3
      e c e b -> 3 distinct, shrink from the left

answer = 3""")
    ),

    "minimum-window-substring": _canvas(
        _ascii("""S = "ADOBECODEBANC"     T = "ABC"

A D O B E C O D E B A N C
^         ^              window "ADOBEC"  contains A,B,C  (6)
          ^     ^        "CODEBA"          contains A,B,C  (6)
                ^   ^    "BANC"            contains A,B,C  (4)

minimum window = "BANC\"""")
    ),

    # ------------------------------------------------- heaps, search, sorting
    "kth-largest-element": _canvas(
        _cells([3, 2, 1, 5, 6, 4], hot=(3, 4))
        + _note("k = 2  →  sorted descending: 6, 5, 4, 3, 2, 1  →  answer 5")
        + _note("Keep a min-heap of size k: the root is the kth largest; push, and pop when size > k.")
    ),

    "k-closest-points-origin": _canvas(
        _ascii("""points [[1,3], [-2,2]]      k = 1

(1,3)  distance^2 = 1 + 9  = 10
(-2,2) distance^2 = 4 + 4  = 8

closest = (-2,2)

compare squared distance; no square root needed""")
    ),

    "k-closest-stars": _canvas(
        _cells([5, 1, 3, 2], hot=(1, 3))
        + _note("k = 2  →  the two smallest distances: 1 and 2")
        + _note("A size-k max-heap keeps the k smallest seen so far.")
    ),

    "find-median-data-stream": _canvas(
        _ascii("""stream: 1, 2, 3

after 1 -> [1]            median 1
after 2 -> [1, 2]         median (1+2)/2 = 1.5
after 3 -> [1, 2, 3]      median 2

two heaps: lower half as a max-heap, upper half as a min-heap
the median is the top of one heap, or the average of both tops""")
    ),

    "merge-k-sorted-lists": _canvas(
        _ascii("""list 1: 1 -> 4 -> 7
list 2: 2 -> 5 -> 8
list 3: 3 -> 6 -> 9

merge: 1 2 3 4 5 6 7 8 9

min-heap holds the current head of each list -> O(N log k)""")
    ),

    "skyline-contour": _canvas(
        _ascii("""buildings [left, right, height]
[2,9,10] [3,7,15] [5,12,12] [15,20,10] [19,24,8]

              15 ----------
              |            |
              |     12 ----|----
   10 --------|     |           |      10 ----
   |          |     |           |      |      |    8 ----
   |          |     |           |      |      |    |
 2-9        3-7   5-12        15-20  19-24

key points: (2,10) (3,15) (7,12) (12,0) (15,10) (20,8) (24,0)""")
        + _note("Sweep left to right; the heap holds heights of buildings still standing.")
    ),

    "search-insert-position": _canvas(
        _cells([1, 3, 5, 6], hot=(2,))
        + _note("target 5  →  found at index 2")
        + _note("target 2  →  belongs between 1 and 3  →  index 1")
        + _note("binary search: O(log n); lo is the insertion point when the loop ends.")
    ),

    "binary-search-rotated": _canvas(
        _ascii("""nums = [4, 5, 6, 7, 0, 1, 2]      target = 0
                ^^^^^^^^^^^  ^^^^^^^^^
                sorted half  sorted half

mid = 7 -> right half [0,1,2] is sorted, 0 is inside it -> go right
answer index 4

one half is always sorted; decide which side the target can be in""")
    ),

    "find-peak-element": _canvas(
        _ascii("""nums = [1, 2, 3, 1]
              ^  ^  ^
            1<2<3>1     peak at index 2 (value 3)

if nums[mid] < nums[mid+1] the peak is to the right, else left
O(log n) — neighbours outside the array count as -infinity""")
    ),

    "sqrt-integer": _canvas(
        _ascii("""x = 8      floor(sqrt(8)) = 2

1*1 = 1
2*2 = 4   <= 8
3*3 = 9   >  8   -> stop

binary search on r in [0, x] for the largest r with r*r <= x""")
    ),

    "cut-wood-binary-search": _canvas(
        _ascii("""heights = [4, 7, 2, 9]      want k = 5 pieces

blade H = 4:  4//4 + 7//4 + 2//4 + 9//4 = 1+1+0+2 = 4  (too few)
blade H = 3:  1 + 2 + 0 + 3 = 6                      (enough)
blade H = 4 fails, so the answer is 3

binary search the blade height, check pieces = sum(h // H) >= k""")
    ),

    "matrix-search-sorted": _canvas(
        _ascii("""rows sorted left->right, columns sorted top->bottom

 1   4   7  11
 2   5   8  12
 3   6   9  16
10  13  14  17

search 9: start top-right (11)
11 > 9 -> move left ; 7 < 9 -> move down ; 8 < 9 -> down ; 9 found

O(m + n), no full scan""")
    ),

    "median-two-sorted-arrays": _canvas(
        _ascii("""a = [1, 3]      b = [2]        merged [1,2,3]  median 2
a = [1, 2]      b = [3, 4]      merged [1,2,3,4] median 2.5

partition both arrays so left half size == right half size
median = max(left) for odd, (max(left)+min(right))/2 for even

O(log(min(m, n))) by binary searching the smaller array""")
    ),

    "find-duplicate-number": _canvas(
        _ascii("""nums = [1, 3, 4, 2, 2]
index:   0  1  2  3  4

treat value as a pointer: 0 -> 1 -> 3 -> 2 -> 4 -> 2
                                                 ^ cycle

Floyd: slow 1 step, fast 2 steps; they meet inside the cycle,
then walk from 0 to find the entry = 2""")
    ),

    "two-sum-sorted": _canvas(
        _cells([2, 7, 11, 15], hot=(0, 1))
        + _note("sorted ascending, target = 9  →  2 + 7 = 9")
        + _note("answer is 1-indexed: [1, 2]")
        + _note("two pointers: move left up when the sum is too small, right down when too big.")
    ),

    "bubble-sort-basic": _canvas(
        _ascii("""[5, 1, 4, 2, 8]

pass 1: 1 4 2 5 8     (8 bubbles to the end)
pass 2: 1 2 4 5 8     (5 fixed)
pass 3: 1 2 4 5 8     no swaps -> stop early

adjacent swaps; each pass fixes one more slot from the right""")
    ),

    "merge-sorted-arrays": _canvas(
        _ascii("""nums1 = [1, 2, 3]
nums2 = [2, 5, 6]

merge: 1 2 2 3 5 6

two pointers, take the smaller head each step -> O(m + n)""")
    ),

    "sort-an-array": _canvas(
        _ascii("""[5, 2, 3, 1]

merge sort: split -> sort halves -> merge
  [5,2] [3,1]
  [2,5] [1,3]
  [1,2,3,5]

quick sort: partition around a pivot, recurse on both sides
both are O(n log n) average""")
    ),

    "majority-element-vote": _canvas(
        _cells([2, 2, 1, 1, 1, 2, 2])
        + _note("the majority value appears more than n/2 = 3 times  →  2 appears 4 times")
        + _note("Boyer-Moore: keep a candidate and a count; matching values +1, others -1, swap when it hits 0.")
    ),

    "group-anagrams": _canvas(
        _ascii("""["eat", "tea", "tan", "ate", "nat", "bat"]

sorted keys:
eat -> aet     tea -> aet     ate -> aet
tan -> ant     nat -> ant
bat -> abt

groups: [eat, tea, ate]  [tan, nat]  [bat]""")
    ),

    # --------------------------------------------------------- graphs & trees
    "course-prerequisites": _canvas(
        _ascii("""prerequisites [[1,0],[2,1]]  ->  take 0, then 1, then 2

0 --> 1 --> 2        no cycle -> possible

cycle case: [[1,0],[0,1]]
0 <--> 1             impossible -> False""")
        + _note("DFS colouring: a back edge to a node still on the stack means a cycle.")
    ),

    "course-schedule-ii": _canvas(
        _ascii("""prerequisites [[1,0],[2,1],[3,2]]

in-degree: 0:0  1:1  2:1  3:1

queue [0] -> emit 0, release 1
queue [1] -> emit 1, release 2
queue [2] -> emit 2, release 3
queue [3] -> emit 3

order: 0 1 2 3""")
    ),

    "all-paths-source-target": _canvas(
        _ascii("""DAG: 0 -> 1 -> 3
      \\       ^
       -> 2 ---

paths from 0 to 3:
  [0, 1, 3]
  [0, 2, 3]

DFS with backtracking: push, recurse, pop.""")
    ),

    "clone-graph": _canvas(
        _ascii("""original            clone (new nodes, same shape)
0 - 1               0' - 1'
|   |               |    |
2 - +               2' - +

hash map: original node -> cloned node
visit a node once; reuse the copy for already-seen neighbours""")
    ),

    "word-ladder-transform": _canvas(
        _ascii("""hit -> hot -> dot -> dog -> cog

each step changes exactly one letter
every intermediate word must be in the dictionary

BFS gives the shortest chain: 5 words, 4 transformations""")
    ),

    "minimum-spanning-tree": _canvas(
        _ascii("""edges sorted by cost: (0,1,1) (1,2,2) (0,2,3) (2,3,4)

take 0-1 (1)   sets {0,1} {2} {3}
take 1-2 (2)   sets {0,1,2} {3}
skip 0-2 (3)   would form a cycle
take 2-3 (4)   all connected

MST cost = 1 + 2 + 4 = 7, using V-1 = 3 edges""")
    ),

    "cheapest-route-weighted-graph": _canvas(
        _ascii("""n = 3, edges [[0,1,4],[1,2,3],[0,2,10]], src 0 -> dst 2

0 --4--> 1 --3--> 2
 \\               ^
  \\-----10------/

Dijkstra settles 1 (4) before 2 (10), so 2 becomes 7, not 10

answer = 7""")
    ),

    "count-shortest-paths": _canvas(
        _ascii("""roads: 0-1 (1), 1-3 (1), 0-2 (1), 2-3 (1)

0 -> 1 -> 3   cost 2
0 -> 2 -> 3   cost 2

two shortest paths -> answer 2

count[node] += count[previous] whenever the distance ties""")
    ),

    "cheapest-flights-k-stops": _canvas(
        _ascii("""flights 0->1 (100), 1->2 (100), 0->2 (500)

k = 0  (no stops, one flight)  -> 0->2 direct = 500
k = 1  (one stop allowed)      -> 0->1->2    = 200

state is (city, stops used), not just city""")
    ),

    "island-perimeter": _canvas(
        _grid([
            ["0", "1", "0", "0"],
            ["1", "1", "1", "0"],
            ["0", "1", "0", "0"],
        ], hot=[(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)])
        + _note("each land cell starts with 4 edges; every shared edge removes 2")
        + _note("5 cells * 4 = 20, shared edges 4 * 2 = 8  ->  perimeter 12")
    ),

    "shortest-path-binary-matrix": _canvas(
        _ascii("""0 0 0        8 directions (including diagonals)
1 1 0
1 1 0        path: (0,0)->(0,1)->(0,2)->(1,2)->(2,2)
             length 5 cells

BFS on the grid; 1 = blocked""")
    ),

    "n-queens-puzzle": _canvas(
        _ascii("""n = 4, one valid board

. Q . .        no two queens share
. . . Q        a row, column or diagonal
Q . . .
. . Q .

check columns + two diagonals (r+c, r-c) in sets""")
    ),

    "container-most-water-3d": _canvas(
        _ascii("""binary matrix -> histogram per row -> largest rectangle

1 0 1 0
1 1 1 1        heights per row: [1,0,1,0] [2,1,2,1]
1 1 1 1                        [3,2,3,2]

largest rectangle in a histogram = 6""")
    ),

    "binary-tree-right-view": _canvas(
        _ascii("""        1          <- 1
       / \\
      2   3        <- 3 (rightmost of the level)
       \\   \\
        5   4      <- 4

answer: [1, 3, 4]""")
        + _note("BFS level by level and take the last node of each level.")
    ),

    "diameter-of-tree": _canvas(
        _ascii("""        1
       / \\
      2   3
     / \\
    4   5
   /
  6

longest path: 6 -> 4 -> 2 -> 5  (4 edges)
or 6 -> 4 -> 2 -> 1 -> 3         (4 edges)

diameter = height(left) + height(right) at some node""")
    ),

    "balanced-tree-check": _canvas(
        _ascii("""balanced                 not balanced
      1                        1
     / \\                      /
    2   3                     2
   / \\                      /
  4   5                     3
                           /
heights differ by <= 1    4

bottom-up: return the height, or -1 as soon as a node is unbalanced""")
    ),

    "symmetric-tree": _canvas(
        _ascii("""        1
       / \\
      2   2
     / \\ / \\
    3  4 4  3      mirror image -> True

compare left.left with right.right, left.right with right.left""")
    ),

    "path-sum-tree": _canvas(
        _ascii("""        5
       / \\
      4   8
     /   / \\
    11  13  4
   / \\      \\
  7   2      1

target 22:  5 -> 4 -> 11 -> 2  = 22   -> True

sum must reach a leaf, not just any node""")
    ),

    "kth-smallest-bst": _canvas(
        _ascii("""        3
       / \\
      1   4
       \\
        2

inorder: 1 2 3 4
k = 1 -> 1      k = 3 -> 3

inorder traversal of a BST is sorted; stop at the kth pop""")
    ),

    "max-depth-n-ary-tree": _canvas(
        _ascii("""1
├── 3
│   ├── 5
│   └── 6
└── 2

depth = 3  (1 -> 3 -> 5)

level-order input: [1, null, 3, 2, 4, null, 5, 6]""")
    ),

    # ------------------------------------------- linked lists & tree orders
    "inorder-traversal": _canvas(
        _ascii("""        2
       / \\
      1   3

left -> root -> right

inorder: 1 2 3      (a BST comes out sorted)""")
    ),

    "preorder-traversal": _canvas(
        _ascii("""        2
       / \\
      1   3

root -> left -> right

preorder: 2 1 3     (useful to copy a tree)""")
    ),

    "postorder-traversal": _canvas(
        _ascii("""        2
       / \\
      1   3

left -> right -> root

postorder: 1 3 2    (useful to delete or evaluate a tree)""")
    ),

    "merge-two-binary-trees": _canvas(
        _ascii("""tree 1        tree 2          merged (sums)
   1             2                  3
  / \\           / \\                / \\
 3   2         1   3              4   5

overlapping nodes add; missing nodes are copied as-is""")
    ),

    "middle-of-linked-list": _canvas(
        _chain([1, 2, 3, 4, 5], "odd length -> middle is 3")
        + _chain([1, 2, 3, 4], "even length -> second middle is 3")
        + _note("slow moves 1 step, fast moves 2; when fast stops, slow is the middle.")
    ),

    "palindrome-linked-list": _canvas(
        _chain([1, 2, 2, 1], "reads the same forwards and backwards -> True")
        + _chain([1, 2, 3], "1 2 3 vs 3 2 1 -> False")
        + _note("Find the middle, reverse the second half, then compare pairwise.")
    ),

    "remove-linked-list-elements": _canvas(
        _chain([1, 2, 6, 3, 4, 5, 6], "before, removing 6")
        + _chain([1, 2, 3, 4, 5], "after")
        + _note("Use a dummy head so removing the first node is not a special case.")
    ),

    "reverse-linked-list-k-group": _canvas(
        _chain([1, 2, 3, 4, 5], "before, k = 2")
        + _chain([2, 1, 4, 3, 5], "after: 5 is left alone because fewer than k remain")
    ),

    "add-two-numbers-list": _canvas(
        _ascii("""digits are stored in reverse order

2 -> 4 -> 3      means 342
5 -> 6 -> 4      means 465
                ------
                 807   ->  7 -> 0 -> 8

add digit by digit, carry 1 to the next node""")
    ),

    "linked-list-cycle-start": _canvas(
        _ascii("""3 -> 2 -> 0 -> -4
     ^              |
     |______________|

slow and fast meet inside the loop
then one pointer restarts at the head; both move 1 step
they meet at the entry node: 2""")
    ),

    "linked-list-nth-from-end": _canvas(
        _chain([1, 2, 3, 4, 5], "n = 2, remove the 2nd from the end")
        + _chain([1, 2, 3, 5], "after: 4 removed")
        + _note("Two pointers n apart: when fast hits the end, slow is just before the target.")
    ),

    "odd-even-linked-list": _canvas(
        _chain([1, 2, 3, 4, 5], "positions 1,3,5 then 2,4")
        + _chain([1, 3, 5, 2, 4], "after regrouping")
        + _note("Relink odd nodes together, then attach the even chain.")
    ),

    "flatten-binary-tree": _canvas(
        _ascii("""        1                1
       / \\                \\
      2   5       -->       2
     / \\   \\                 \\
    3   4   6                 3
                              \\
                               4
                                \\
                                 5
                                  \\
                                   6

preorder order, all right pointers, no left children""")
    ),

    "inorder-successor-bst": _canvas(
        _ascii("""        5
       / \\
      3   6
     / \\
    2   4

p = 4  ->  successor is 5  (next value in inorder: 2 3 4 5 6)
p = 6  ->  no successor

walk right once then leftmost, or track the last ancestor you turned left from""")
    ),

    "bst-iterator": _canvas(
        _ascii("""        7
       / \\
      3   15
         /  \\
        9    20

next() sequence: 3, 7, 9, 15, 20

stack holds the left spine; on next(), pop and push the right child's spine""")
    ),

    "count-good-nodes": _canvas(
        _ascii("""        3
       / \\
      1   4
     / \\  /
    3  1 5

good = no node on the root path is greater than it
3 good, 4 good, 5 good, 3 (left leaf) good  ->  4 good nodes

carry the max value seen so far down the recursion""")
    ),

    "longest-univalue-path": _canvas(
        _ascii("""        5
       / \\
      4   5
     / \\   \\
    1   1   5

longest path where every node has the same value:
5 -> 5 -> 5   (2 edges)

answer = 2""")
    ),

    "path-sum-iii": _canvas(
        _ascii("""        10
       /  \\
      5   -3
     / \\    \\
    3   2    11
   / \\   \\
  3  -2   1

target 8:   5 -> 3        (2 paths at different depths)
            5 -> 2 -> 1
            10 -> -3 -> 11? no

prefix sums on the root path, count matching (current - target)""")
    ),

    "zigzag-level-order": _canvas(
        _ascii("""        3
       / \\
      9   20
         /  \\
        15   7

level 0: [3]
level 1: [20, 9]     <- reversed
level 2: [15, 7]

result: [[3], [20, 9], [15, 7]]""")
    ),

    "serialize-tree": _canvas(
        _ascii("""        1
       / \\
      2   3
         / \\
        4   5

preorder with nulls marked as #:
1,2,#,#,3,4,#,#,5,#,#

deserialize rebuilds the same shape in one pass""")
    ),

    # --------------------------------------------- backtracking & recursion
    "combination-sum": _canvas(
        _ascii("""candidates [2,3,6,7]   target 7

2+2+3 = 7        [2,2,3]
7     = 7        [7]

reuse allowed: recurse with the same index, stop when the sum exceeds the target""")
    ),

    "generate-all-subsets": _canvas(
        _ascii("""nums = [1, 2, 3]

[] [1] [2] [3] [1,2] [1,3] [2,3] [1,2,3]

for each element: either include it or skip it -> 2^n subsets""")
    ),

    "generate-parentheses": _canvas(
        _ascii("""n = 2

(())   ()()

rule: add '(' while open < n
      add ')' while close < open""")
    ),

    "permutation-generator": _canvas(
        _ascii("""nums = [1, 2, 3]      n! = 6 orders

123 132 213 231 312 321

swap the current position with each later index, recurse, swap back""")
    ),

    "palindrome-partitioning": _canvas(
        _ascii("""s = "aab"

a | a | b
aa | b

every piece must be a palindrome -> 2 partitions""")
    ),

    "find-leaves-binary-tree": _canvas(
        _ascii("""        1
       / \\
      2   3
     / \\   \\
    4   5   6

leaves layer 1: [4, 5, 6]   remove them
leaves layer 2: [2, 3]
leaves layer 3: [1]

[[4,5,6], [2,3], [1]]""")
    ),

    "flatten-nested-list": _canvas(
        _ascii("""[1, [2, [3, 4]], 5]

      ->  [1, 2, 3, 4, 5]

recurse into every list; append scalars in order""")
    ),

    "power-function": _canvas(
        _ascii("""pow(2, 10)

2^10 = (2^5)^2
2^5  = 2 * (2^2)^2
even exponent -> square half; odd -> multiply one extra factor

O(log n) multiplications""")
    ),

    # ------------------------------------------------------ greedy & intervals
    "jump-game-greedy": _canvas(
        _ascii("""nums = [2, 3, 1, 1, 4]

reachable end after each index:
0 -> up to 2
1 -> up to 4      covers the last index -> True

track the farthest index reachable so far""")
    ),

    "gas-station-circuit": _canvas(
        _ascii("""gas  = [1, 2, 3, 4, 5]
cost = [3, 4, 5, 1, 2]

net:  -2 -2 -2 +3 +3     total = 0 -> a circuit exists

start after the last point where the running sum went negative: index 3""")
    ),

    "candy-distribution": _canvas(
        _ascii("""ratings [1, 0, 2]

left pass:  1 1 2      (higher than the left neighbour -> +1)
right pass: 2 1 2      (higher than the right neighbour -> +1)

candies = 2 + 1 + 2 = 5""")
    ),

    "task-scheduler": _canvas(
        _ascii("""tasks A A A B B B, cooldown n = 2

A B idle A B idle A B    -> 8 intervals

(max count - 1) * (n + 1) + (tasks with the max count)""")
    ),

    "three-sum-triplets": _canvas(
        _ascii("""nums = [-1, 0, 1, 2, -1, -4]

sort: -4 -1 -1 0 1 2

-1 + 0 + 1 = 0   -> [-1, 0, 1]
-1 -1 + 2  = 0   -> [-1, -1, 2]

fix one number, then two pointers on the rest""")
    ),

    "container-with-most-water": _canvas(
        _ascii("""height = [1,8,6,2,5,4,8,3,7]

L at 8, R at 7: width 7, area min(8,7)*7 = 49

move the shorter side inward each step -> O(n)""")
    ),

    "largest-rectangle-histogram": _canvas(
        _ascii("""heights = [2, 1, 5, 6, 2, 3]

      █
      █ █
█     █ █
█ █ █ █ █

bars 5 and 6 give 5*2 = 10

monotonic stack: pop when a shorter bar arrives""")
    ),

    "minimum-size-subarray-sum": _canvas(
        _ascii("""nums = [2, 3, 1, 2, 4, 3]     target 7

[4, 3] sums to 7 -> length 2

sliding window: grow until sum >= target, then shrink from the left""")
    ),

    "sliding-window-max": _canvas(
        _ascii("""nums = [1, 3, -1, -3, 5, 3, 6, 7]     k = 3

windows:     3   3   5   5   6   7

monotonic deque of indices, largest at the front""")
    ),

    "fruit-into-baskets": _canvas(
        _ascii("""fruits = [1, 2, 1, 2, 3]

longest window with at most 2 distinct types: [1,2,1,2] -> 4

slide the window; shrink when a third type appears""")
    ),

    "subarray-sum-equals-k": _canvas(
        _ascii("""nums = [1, 1, 1]     k = 2

[1,1] at 0..1 and 1..2  -> 2

prefix sums: count how often (prefix - k) has been seen""")
    ),

    # --------------------------------------------------------------- design
    "lru-cache-design": _canvas(
        _ascii("""capacity 2

put(1,1) put(2,2)      order: 1 2 (1 is oldest)
get(1)                 order: 2 1 (1 is now newest)
put(3,3)               evicts 2 -> order: 1 3

hash map + doubly linked list: O(1) get and put""")
    ),

    "min-stack": _canvas(
        _ascii("""push 5   stack [5]      min 5
push 3   stack [5,3]    min 3
pop      stack [5]      min 5

keep a parallel stack of minimums so getMin is O(1)""")
    ),

    "design-twitter": _canvas(
        _ascii("""postTweet(1, 5)
postTweet(1, 3)
postTweet(2, 6)
getNewsFeed(1)  ->  [6, 3, 5]   (followee 2 plus self, newest first)

merge the followees' tweet lists with a heap, cap at 10""")
    ),

    "kth-largest-stream": _canvas(
        _ascii("""k = 3, initial [4, 5, 8, 2]

add 3  -> 3rd largest of [2,3,4,5,8] = 4
add 5  -> 3rd largest = 5
add 10 -> 3rd largest = 5

keep a min-heap of size k; the root is the answer""")
    ),

    "trie-builder": _canvas(
        _ascii("""insert apple, app

(root) -> a -> p -> p -> l -> e  (*)
                    \\-> (*)

search("app")   -> True   (node marked as a word)
starts("ap")    -> True   (path exists)""")
    ),

    # ---------------------------------------------------------------- grids
    "rotate-image-matrix": _canvas(
        _ascii("""1 2 3        7 4 1
4 5 6   ->   8 5 2
7 8 9        9 6 3

transpose (swap i,j) then reverse every row""")
    ),

    "matrix-diagonal-traverse": _canvas(
        _ascii("""1 2 3
4 5 6
7 8 9

order: 1 | 2 4 | 7 5 3 | 6 8 | 9
       up  down   up      down  up

walk r+c diagonals, flipping direction each time""")
    ),

    "matrix-zero-spreader": _canvas(
        _ascii("""1 1 1        1 0 1
1 0 1   ->   0 0 0
1 1 1        1 0 1

remember which rows and columns had a zero, then zero them""")
    ),

    "rotting-spread": _canvas(
        _ascii("""2 1 1        2 2 1
1 1 0   ->   2 2 0
0 1 1        0 2 1

minute 1: the 1s next to a 2 turn rotten
BFS from all rotten cells at once; answer 4 minutes""")
    ),

    "surrounded-regions": _canvas(
        _ascii("""X X X X        X X X X
X O O X   ->   X X X X
X X O X        X X X X
X O X X        X O X X

an O touching the border is safe; flood fill from the border""")
    ),

    "pacific-atlantic-water": _canvas(
        _ascii("""heights
1 2 2 3 5
3 2 3 4 4
2 4 5 3 1
6 7 1 4 5
5 1 1 2 4

water flows to equal or lower neighbours
cells reaching BOTH oceans: reverse BFS from each border""")
    ),

    "word-search-grid": _canvas(
        _ascii("""A B C E
S F C S
A D E E

word "ABCCED" -> A(0,0) B(0,1) C(0,2) C(1,2) E(2,2) D(2,1)

DFS in 4 directions, mark visited, backtrack""")
    ),

    "valid-sudoku": _canvas(
        _ascii("""5 3 . | . 7 . | . . .
6 . . | 1 9 5 | . . .

rule: no repeat in a row, column or 3x3 box

track seen digits per row, per column and per box""")
    ),

    # --------------------------------------------------------------- arrays
    "two-pointer-remove-duplicates": _canvas(
        _cells([1, 1, 2, 2, 3], hot=(0, 2, 4))
        + _note("unique prefix becomes 1, 2, 3  ->  k = 3")
        + _note("write pointer places each new value; read pointer scans.")
    ),

    "rotate-array": _canvas(
        _cells([1, 2, 3, 4, 5, 6, 7])
        + _note("rotate right by k = 3")
        + _cells([5, 6, 7, 1, 2, 3, 4])
        + _note("reverse all, reverse first k, reverse the rest.")
    ),

    "product-except-self": _canvas(
        _ascii("""nums = [1, 2, 3, 4]

prefix:  1  1  2  6
suffix: 24 12  4  1
result: 24 12  8  6

out[i] = prefix product * suffix product, no division""")
    ),

    "single-number-xor": _canvas(
        _ascii("""nums = [4, 1, 2, 1, 2]

4 ^ 1 ^ 2 ^ 1 ^ 2 = 4

x ^ x = 0 and x ^ 0 = x, so pairs cancel out""")
    ),

    "number-of-1-bits": _canvas(
        _ascii("""n = 11  ->  1011

1011 & 1 = 1   count 1
n >>= 1 ...

or: n &= n - 1 clears the lowest set bit, so count the iterations""")
    ),

    "reverse-words-sentence": _canvas(
        _ascii(""""  the sky  is blue  "

-> "blue is sky the"

split on whitespace, reverse the list, join with one space""")
    ),

    "longest-substring-without-repeating": _canvas(
        _ascii("""s = "abcabcbb"

window "abc" -> length 3, then 'a' repeats -> move the start

last seen index per character; start = max(start, last + 1)""")
    ),

    "sort-k-sorted-array": _canvas(
        _ascii("""nums = [2, 1, 4, 3, 6, 5]     k = 2

every element is at most 2 places from its sorted spot

min-heap of size k+1: push, pop the smallest each step""")
    ),

    "top-k-frequent-elements": _canvas(
        _ascii("""nums = [1, 1, 1, 2, 2, 3]     k = 2

counts: 1 -> 3,  2 -> 2,  3 -> 1

top 2: [1, 2]

bucket by frequency, or a size-k heap""")
    ),

    "simplify-path": _canvas(
        _ascii(""""/a/./b/../../c/"

split on '/', use a stack:
"a" push      "b" push
"." skip      ".." pop

result "/c\"""")
    ),

    "number-to-roman": _canvas(
        _ascii("""1994 -> MCMXCIV

1000 M
 900 CM
  90 XC
   4 IV

greedy over value-symbol pairs, largest first""")
    ),

    "integer-to-english": _canvas(
        _ascii("""12345 -> "Twelve Thousand Three Hundred Forty Five"

12 | 345
thousands  hundreds/tens/ones

handle 0-19, tens, hundreds, then scale words""")
    ),

    "max-points-on-line": _canvas(
        _ascii("""points [[1,1],[2,2],[3,3]]

all three share the slope 1 -> 3 points

for each point, count slopes to the others in a hash map""")
    ),

    "minimum-path-cost-grid": _canvas(
        _ascii("""1 3 1
1 5 1
4 2 1

best route: 1 -> 3 -> 1 -> 1 -> 1 = 7

dp[r][c] = cost + min(above, left)""")
    ),

    "path-minimum-effort": _canvas(
        _ascii("""heights
1 2 2
3 8 2
5 3 5

effort = max height change along the path -> 2

Dijkstra where the distance is the largest step so far""")
    ),

    # ------------------------------------------------------- final sweep
    "accounts-merge": _canvas(
        _ascii("""accounts:
  John  a@x  b@x
  John  b@x  c@x
  Mary  m@x

a@x and c@x share b@x -> one account:
  John  a@x  b@x  c@x
  Mary  m@x

union-find on emails, then group by root""")
    ),

    "alien-dictionary": _canvas(
        _ascii("""words ["wrt", "wrf", "er", "ett", "rftt"]

wrt < wrf   ->  t before f
wrf < er    ->  w before e
er  < ett   ->  r before t
ett < rftt  ->  e before r

order: w e r t f""")
    ),

    "critical-servers-network": _canvas(
        _ascii("""0 --- 1 --- 3
 \\   /
  \\ /
   2

edges 0-1, 1-2, 2-0 form a cycle (no single edge breaks it)
edge 1-3 is a bridge: removing it isolates 3

Tarjan: low[child] > disc[parent] -> bridge""")
    ),

    "max-water-flow": _canvas(
        _ascii("""source S, sink T

S --10--> A --5--> T
S --8---> B --8--> T

bottleneck per path: min(10,5) = 5, min(8,8) = 8
total flow = 13 (min cut = 13)

BFS for augmenting paths (Edmonds-Karp)""")
    ),

    "reconstruct-itinerary": _canvas(
        _ascii("""tickets [MUC,LHR] [JFK,MUC] [SFO,SJC] [LHR,SFO]

start JFK

JFK -> MUC -> LHR -> SFO -> SJC

use every ticket once: Hierholzer, always take the smallest next
city and build the route backwards""")
    ),

    "regular-expression-match": _canvas(
        _ascii("""s = "aab"      p = "c*a*b"

c*  -> zero copies of c
a*  -> two copies of a      matches "aa"
b   -> one b                matches "b"

'.' matches any single character, '*' repeats the previous element
dp[i][j]: does s[:i] match p[:j]""")
    ),

    "word-ladder": _canvas(
        _ascii("""hit -> hot -> dot -> dog -> cog
         \\-> lot -> log -/

shortest chain = 5 words (4 changes)

BFS over one-letter mutations; only dictionary words allowed""")
    ),

    "word-search-ii": _canvas(
        _ascii("""board        words ["oath", "pea", "eat", "rain"]

o a t h      oath: o(0,0) a(0,1) t(0,2) h(0,3)
a b c d      eat : e(2,2) a(1,2) t(0,2)? no -> e-a-t path
e f g h

put the words in a trie, then DFS the board once""")
    ),

    "number-of-provinces": _canvas(
        _ascii("""isConnected
1 1 0
1 1 0        cities 0 and 1 connected, 2 alone
0 0 1

provinces = 2

union-find or DFS over the adjacency matrix""")
    ),

    "minimum-height-trees": _canvas(
        _ascii("""path 0 - 1 - 2 - 3

root 1 -> height 2
root 2 -> height 2

answer [1, 2]

peel leaves layer by layer (topological trim) until 1-2 nodes remain""")
    ),

    "top-k-frequent": _canvas(
        _ascii("""nums = [1, 1, 1, 2, 2, 3]     k = 2

counts: 1 -> 3,  2 -> 2,  3 -> 1

top 2 most frequent: [1, 2]""")
    ),

    "range-sum-query": _canvas(
        _ascii("""nums = [-2, 0, 3, -5, 2, -1]

prefix: 0 -2 -2  1 -4 -2 -3

sum(0, 2) = prefix[3] - prefix[0] = 1 - 0 = 1
sum(2, 5) = prefix[6] - prefix[2] = -3 - (-2) = -1

build the prefix array once -> O(1) per query""")
    ),

    "stock-span-calculator": _canvas(
        _ascii("""prices 100 80 60 70 60 75 85
spans    1  1  1  2  1  4  6

span = consecutive days back with price <= today

monotonic decreasing stack of (price, span)""")
    ),

    "sum-of-subarray-minimums": _canvas(
        _ascii("""nums = [3, 1, 2, 4]

subarrays and their minimums:
[3]=3 [1]=1 [2]=2 [4]=4
[3,1]=1 [1,2]=1 [2,4]=2
[3,1,2]=1 [1,2,4]=1
[3,1,2,4]=1
                       total = 17

for each element: how many subarrays have it as the minimum""")
    ),

    "peak-profit-window": _canvas(
        _ascii("""prices = [7, 1, 5, 3, 6, 4]

buy 1, sell 6  ->  profit 5

track the minimum price so far; profit = price - min_so_far""")
    ),

    "max-probability-path": _canvas(
        _ascii("""edges (0,1) p .5   (1,2) p .5   (0,2) p .2

0 -> 2 direct           0.2
0 -> 1 -> 2             0.25

answer 0.25

Dijkstra with a max-heap on probability (multiply along the way)""")
    ),

    "cheapest-flight-discount": _canvas(
        _ascii("""flights 0->1 (10), 1->2 (10)

no discount:      20
discount 0->1:    5 + 10 = 15
discount 1->2:    10 + 5 = 15

state (city, discount_used): 15""")
    ),

    "bitwise-and-range": _canvas(
        _ascii("""left 5, right 7   ->   101 & 110 & 111 = 100 = 4

the answer is the common prefix of left and right

shift both right until equal, then shift back""")
    ),

    "coin-game-winner": _canvas(
        _ascii("""coins [8, 15, 3, 7]

players take from either end
first player wins? yes -> True

dp[i][j] = max(coins[i] - dp[i+1][j], coins[j] - dp[i][j-1])""")
    ),

    "count-islands-perimeter": _canvas(
        _grid([
            ["0", "1", "0"],
            ["1", "1", "1"],
            ["0", "1", "0"],
        ], hot=[(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)])
        + _note("plus shape: 5 cells, 4 shared edges")
        + _note("perimeter = 5*4 - 4*2 = 12")
    ),

    "count-of-smaller-numbers-after-self": _canvas(
        _ascii("""nums = [5, 2, 6, 1]

5 -> 2, 1          = 2
2 -> 1             = 1
6 -> 1             = 1
1 -> none          = 0

counts [2, 1, 1, 0]

merge sort counting inversions, or a Fenwick tree""")
    ),

    "find-all-duplicates": _canvas(
        _cells([4, 3, 2, 7, 8, 2, 3, 1], hot=(2, 3))
        + _note("values in 1..n, each appears once or twice  ->  duplicates [2, 3]")
        + _note("negate the value at index |x|-1 to mark visits; a second hit is a duplicate.")
    ),

    "find-anagram-windows": _canvas(
        _ascii("""s = "cbaebabacd"     p = "abc"

windows of length 3:
cba (0) ok   bae(1) no   aeb(2) no   eba(3) no
bab(4) no    aba(5) no   bac(6) ok

indices [0, 6]

sliding window of character counts""")
    ),

    "generate-ip-addresses": _canvas(
        _ascii(""""25525511135"

255.255.11.135
255.255.111.35

four parts, each 0-255, no leading zeros

backtrack: place 1-3 digits per part, four parts total""")
    ),

    "longest-subarray-sum-k": _canvas(
        _ascii("""nums = [1, 2, 3, 1, 1, 1, 1]     K = 3

[1,2] [3] [1,1,1] -> longest is 3

positive numbers -> sliding window: shrink while sum > K""")
    ),

    "max-subarray-length-k": _canvas(
        _ascii("""nums = [1, 4, 2, 10, 23, 3, 1, 0, 20]     k = 4

windows of length 4:
1+4+2+10 = 17
4+2+10+23 = 39   <- max
...

sliding window: add the entering value, subtract the leaving one""")
    ),

    "min-bracket-additions": _canvas(
        _ascii("""s = "())("

( ) ) (     one extra ')' and one unmatched '('
            -> 2 insertions needed

count opens; when a ')' has no open, add one; finish by closing leftovers""")
    ),

    "min-cost-reach-in-time": _canvas(
        _ascii("""maxTime 30, fees [5,1,2,20,20,3]
edges 0-1(10) 1-2(10) 2-5(10) 0-3(1) 3-4(10) 4-5(10)

0->1->2->5  time 30  fee 5+1+2+3 = 11
0->3->4->5  time 21  fee 5+20+20+3 = 48

cheapest within the time budget = 11

Dijkstra over (city, elapsed time) ordered by fee""")
    ),

    "number-of-connected-components": _canvas(
        _ascii("""n = 5, edges [[0,1],[1,2],[3,4]]

0 - 1 - 2      3 - 4       (node 4? no: 0-1-2 and 3-4)

components = 2

union each edge, count distinct roots""")
    ),

    "number-of-ways-to-decode": _canvas(
        _ascii("""s = "1*"      '*' is any digit 1-9

1 1 -> 11 (K)   1 2 -> 12 (L)   ...   1 9 -> 19 (S)
11..19 are all valid letters  -> 9 + 9 = 18

dp[i] = dp[i-1] * 9 (single '*')
      + pair rules for two-character blocks""")
    ),

    "palindromic-substrings-count": _canvas(
        _ascii(""""abc"  ->  a, b, c                    = 3
"aaa"  ->  a,a,a, aa,aa, aaa           = 6

expand around every centre (2n-1 centres, odd and even)""")
    ),

    "prefix-tree-wildcard": _canvas(
        _ascii("""words: bad, dad, mad
search("pad")  -> False
search(".ad")  -> True   (any letter + ad)
search("b..")  -> True

'.' branches into every child at that depth""")
    ),

    "prison-cells-after-n-days": _canvas(
        _ascii("""8 cells, ends are always 0
a cell becomes 1 if both neighbours were equal

state repeats (at most 2^6 = 64 patterns)
detect the cycle and skip whole periods""")
    ),

    "remove-element-inplace": _canvas(
        _cells([3, 2, 2, 3], hot=(0, 3))
        + _note("val = 3  ->  keep [2, 2], return length 2")
        + _note("write pointer keeps non-matching values at the front.")
    ),

    "restricted-paths-first-last": _canvas(
        _ascii("""n = 5, edges 1-2(3) 1-3(3) 2-3(1) 1-4(2) 5-2(2) 3-5(1) 5-4(10)

dist to 5:  1:5  2:2  3:1  4:10  5:0

paths from 1 where distance strictly decreases:
1(5) -> 2(2) -> 3(1) -> 5(0)
1(5) -> 3(1) -> 5(0)
1(5) -> 2(2) -> 5(0)

3 restricted paths""")
    ),

    "shortest-through-waypoint": _canvas(
        _ascii("""n = 4, edges 0->2 (10), 2->1 (1), 1->3 (1)
src 0, via 2, dst 3

0 -> 2      = 10
2 -> 1 -> 3 = 2

total 12

run Dijkstra twice: src->via and via->dst""")
    ),

    "smallest-missing-positive": _canvas(
        _cells([3, 4, -1, 1])
        + _note("positive values present: 1, 3, 4  ->  the smallest missing positive is 2")
        + _note("place each value x at index x-1, then scan for the first index that does not match.")
    ),

    "sorted-array-probe": _canvas(
        _ascii("""timeline [1, 3, 5, 7, 9, 11]      target 7

lo=0 hi=5 mid=2 (5) -> go right
lo=3 hi=5 mid=4 (9) -> go left
lo=3 hi=4 mid=3 (7) -> found at index 3

binary search halves the range each step""")
    ),

    "subarray-sum-divisible-k": _canvas(
        _ascii("""nums = [4, 5, 0, -2, -3, 1]     k = 5

prefix sums: 4 9 9 7 4 5
remainders:  4 4 4 2 4 0

pairs with the same remainder -> divisible subarray
7 such pairs""")
    ),

    "top-k-words": _canvas(
        _ascii("""words ["i","love","leetcode","i","love","coding"], k = 2

counts: i:2  love:2  leetcode:1  coding:1

sort by count desc, then alphabetically:
["i", "love"]

heap or bucket by frequency""")
    ),

    "two-sum-closest": _canvas(
        _ascii("""nums = [1, 3, 4, 7, 10]     target 15

1+10=11  3+10=13  4+10=14  7+10=17

closest sum to 15 is 14 (4 + 10)

sort, then two pointers and track the best difference""")
    ),

    "word-path-search": _canvas(
        _ascii("""A B C E
S F C S
A D E E

"SEE" -> S(1,3) E(2,2) E(2,3)   adjacent cells only

DFS from every cell, no reuse of a cell in the same path""")
    ),

    "stack-using-queues": _canvas(
        _ascii("""push 1, 2      queue [1, 2]

pop -> must return 2 (LIFO)
rotate: pop 1 and push it back, then pop 2

or keep one queue and reverse on push -> O(n) push, O(1) pop""")
    ),

    # ------------------------------------------------------------- ML batch
    "cnn-max-pooling": _canvas(
        _ascii("""input 4x4, kernel 2, stride 2

1 3 2 4        max of each 2x2 block
5 6 7 8   ->   6  8
9 1 2 3       9  4
4 5 6 7

out[r][c] = max over the kernel window""")
    ),

    "edge-detection-convolution": _canvas(
        _ascii("""kernel (horizontal edges)
 1  1  1
 0  0  0
-1 -1 -1

out[r][c] = sum of input * kernel over the 3x3 window
(no padding -> output is (H-2) x (W-2))""")
    ),

    "transformer-attention-matrix": _canvas(
        _ascii("""Q, K, V each n x d

scores = Q @ K^T / sqrt(d)
weights = softmax(scores, axis=-1)
out     = weights @ V

each row of weights sums to 1""")
    ),

    "transformer-multi-head-attention": _canvas(
        _ascii("""H heads, each with its own Q, K, V slice of size d/H

head_i = softmax(Q_i K_i^T / sqrt(d/H)) V_i

concat all heads -> W_o projection

each head can attend to a different relationship""")
    ),

    "mlp-forward-pass": _canvas(
        _ascii("""layer 1:  h = relu(X @ W1 + b1)
layer 2:  y = h @ W2 + b2

X (n x d) -> W1 (d x h) -> relu -> W2 (h x o) -> y (n x o)

shapes must line up: (n x d)(d x h) = (n x h)""")
    ),

    "svm-hyperplane": _canvas(
        _ascii("""decision: W^T x + b

score > 0  -> class 1
score < 0  -> class 0

the margin is 2 / ||W||

return the raw score, or the sign for the label""")
    ),

    "svm-hyperplane-classifier": _canvas(
        _ascii("""x = [2, 3]   W = [1, -1]   b = 0.5

W^T x + b = 2 - 3 + 0.5 = -0.5  ->  class 0

sign decides the class; |score| is the distance from the boundary""")
    ),

    "predict-house-price": _canvas(
        _ascii("""data (size_sqft, price):
1000 -> 200k
1500 -> 275k
2000 -> 350k

fit price = m * size + c  (least squares)
predict for 1800 -> m*1800 + c

slope m = cov(x, y) / var(x)""")
    ),

    "customer-segmentation": _canvas(
        _ascii("""2D points, k = 2, one iteration

1. assign each point to the nearest centroid
2. move each centroid to the mean of its points

repeat until the assignment stops changing""")
    ),

    "customer-segmentation-kmeans": _canvas(
        _ascii("""points (1,1) (2,1) (8,8) (9,8)
centroids (1,1) and (9,8)

assignment: the two left points -> c1, the two right -> c2
new c1 = (1.5, 1)      new c2 = (8.5, 8)""")
    ),

    "image-compression-pca": _canvas(
        _ascii("""X (n_samples x d_features), centred

cov = X^T X / (n-1)
take the top k eigenvectors
Z = X @ V_k        (n x k)   compressed

reconstruction: Z @ V_k^T""")
    ),

    "embedding-similarity-tsne": _canvas(
        _ascii("""pairs (i, j)

p_j|i = exp(-||xi - xj||^2 / 2 sigma_i^2) / sum_k exp(...)

the unnormalised similarity is just the numerator

symmetric: p_ij = (p_j|i + p_i|j) / 2n""")
    ),

    "sms-spam-bayes": _canvas(
        _ascii("""P(spam | words) ~ P(spam) * prod P(word | spam)

log space to avoid underflow:
score = log P(spam) + sum log P(word | spam)

compare with the ham score -> pick the larger""")
    ),

    "spam-classifier-logistic": _canvas(
        _ascii("""z = W^T x + b
p = 1 / (1 + exp(-z))

p >= 0.5 -> spam (1), else ham (0)

sigmoid squashes any score into [0, 1]""")
    ),

    "credit-risk-random-forest": _canvas(
        _ascii("""3 trees vote on the class

tree 1 -> 0
tree 2 -> 1
tree 3 -> 1

majority -> 1

ties: fall back to the average of the leaf probabilities""")
    ),

    "customer-churn-gradient-boosting": _canvas(
        _ascii("""start with the base prediction (mean churn)

round 1: fit a tree to the residuals, add lr * tree
round 2: fit to the new residuals, add again

final = base + lr * sum(trees)

each tree fixes the previous ones' mistakes""")
    ),

    "loan-approval-decision-tree": _canvas(
        _ascii("""income > 50k ?
  yes -> credit > 700 ?  yes -> approve
                         no  -> reject
  no  -> reject

walk the tree from the root, branch on each feature test""")
    ),

    "optimal-job-allocation": _canvas(
        _ascii("""cost matrix (worker x job)
9 2 7
6 4 3
5 8 1

assignment: w0->j1 (2), w1->j2 (3), w2->j0 (5)  = 10

Hungarian algorithm, or DP over bitmasks for small n""")
    ),

}

# Mermaid versions for problems whose shape is a graph, tree or chain.
MERMAID_ILLUSTRATIONS = {
    "lowest-common-ancestor": """flowchart TB
    n3((3)) --> n5((5))
    n3 --> n1((1))
    n5 --> n6((6))
    n5 --> n2((2))
    n2 --> n7((7))
    n2 --> n4((4))
    n1 --> n0((0))
    n1 --> n8((8))""",

    "invert-binary-tree": """flowchart TB
    a4((4)) --> a2((2))
    a4 --> a7((7))
    a2 --> a1((1))
    a2 --> a3((3))
    a7 --> a6((6))
    a7 --> a9((9))""",

    "depth-of-forest": """flowchart TB
    d1((1)) --> d2((2))
    d1 --> d3((3))
    d2 --> d4((4))
    d4 --> d6((6))
    d3 --> d5((5))""",

    "tree-level-snapshot": """flowchart TB
    t3((3)) --> t9((9))
    t3 --> t20((20))
    t20 --> t15((15))
    t20 --> t7((7))""",

    "bst-validator": """flowchart TB
    b5((5)) --> b1((1))
    b5 --> b4((4))
    b4 --> b3((3))
    b4 --> b6((6))""",

    "binary-tree-right-view": """flowchart TB
    r1((1)) --> r2((2))
    r1 --> r3((3))
    r2 --> r5((5))
    r3 --> r4((4))""",

    "diameter-of-tree": """flowchart TB
    p1((1)) --> p2((2))
    p1 --> p3((3))
    p2 --> p4((4))
    p2 --> p5((5))
    p4 --> p6((6))""",

    "symmetric-tree": """flowchart TB
    s1((1)) --> s2a((2))
    s1 --> s2b((2))
    s2a --> s3a((3))
    s2a --> s4a((4))
    s2b --> s4b((4))
    s2b --> s3b((3))""",

    "path-sum-tree": """flowchart TB
    q5((5)) --> q4((4))
    q5 --> q8((8))
    q4 --> q11((11))
    q11 --> q7((7))
    q11 --> q2((2))
    q8 --> q13((13))
    q8 --> q4b((4))
    q4b --> q1((1))""",

    "network-delay-time": """flowchart LR
    n2((2)) -->|1| n1((1))
    n2 -->|1| n3((3))
    n3 -->|1| n4((4))""",

    "shortest-distances-from-source": """flowchart LR
    s0((0)) -->|2| s1((1))
    s1 -->|3| s2((2))
    s0 -->|10| s3((3))""",

    "course-prerequisites": """flowchart LR
    c0((0)) --> c1((1))
    c1 --> c2((2))""",

    "course-schedule-ii": """flowchart LR
    k0((0)) --> k1((1))
    k1 --> k2((2))
    k2 --> k3((3))""",

    "clone-graph": """flowchart LR
    g0((0)) --- g1((1))
    g0 --- g2((2))
    g1 --- g2""",

    "word-ladder-transform": """flowchart LR
    w1[hit] --> w2[hot]
    w2 --> w3[dot]
    w3 --> w4[dog]
    w4 --> w5[cog]""",

    "minimum-spanning-tree": """flowchart LR
    m0((0)) ---|1| m1((1))
    m1 ---|2| m2((2))
    m2 ---|4| m3((3))
    m0 -.-|3| m2""",

    "flip-the-chain": """flowchart LR
    l1((1)) --> l2((2))
    l2 --> l3((3))
    l3 --> l4((4))
    l4 --> l5((5))""",

    "merge-two-rails": """flowchart LR
    a1((1)) --> a3((3))
    a3 --> a5((5))
    b2((2)) --> b4((4))
    b4 --> b6((6))""",

    "detect-cycle-list": """flowchart LR
    c1((1)) --> c2((2))
    c2 --> c3((3))
    c3 --> c4((4))
    c4 -->|back to 2| c2""",

    "reverse-linked-list-k-group": """flowchart LR
    k1((1)) --> k2((2))
    k2 --> k3((3))
    k3 --> k4((4))
    k4 --> k5((5))""",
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
            problem.illustration_format = "html"
            problem.illustration_source = None
            updated += 1

        for slug, source in MERMAID_ILLUSTRATIONS.items():
            problem = Problem.query.filter_by(slug=slug).first()
            if problem is None:
                missing.append(slug)
                continue
            problem.illustration = ""
            problem.illustration_format = "mermaid"
            problem.illustration_source = source
            updated += 1
        db.session.commit()
        print(f"illustrations set: {updated}")
        if missing:
            print(f"missing slugs: {', '.join(missing)}")


if __name__ == "__main__":
    seed()
    sys.exit(0)
