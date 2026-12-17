"""Futoshiki Blitz solver: bitmask domains, bound pruning, MRV search.

Speed is the score, so the design is deliberately small:
- one integer bitmask per cell (bit v-1 set means value v is possible)
- singleton propagation into row/column peers
- inequality bound pruning (a < b caps a below max(b), floors b above min(a))
- branch on the smallest domain larger than one (MRV)
No imports beyond os/sys/pathlib, no allocation-heavy structures.
"""
import os
import pathlib
import sys


def propagate(dom, peers, less_than, greater_than, full):
    """Prune domains in place. Return False on contradiction."""
    changed = True
    while changed:
        changed = False
        for cell, mask in enumerate(dom):
            if mask == 0:
                return False
            if mask & (mask - 1) == 0:  # singleton: peers lose this value
                for peer in peers[cell]:
                    if dom[peer] & mask:
                        dom[peer] &= ~mask
                        if dom[peer] == 0:
                            return False
                        changed = True
            # cell < other: cell cannot hold values >= max(other)
            for other in less_than[cell]:
                top = dom[other].bit_length()  # max possible value of other
                allowed = (1 << (top - 1)) - 1 if top > 1 else 0
                if dom[cell] & ~allowed:
                    dom[cell] &= allowed
                    if dom[cell] == 0:
                        return False
                    changed = True
            # cell > other: cell cannot hold values <= min(other)
            for other in greater_than[cell]:
                low_bit = dom[other] & -dom[other]
                floor = low_bit.bit_length()  # min possible value of other
                allowed = full & ~((1 << floor) - 1)
                if dom[cell] & ~allowed:
                    dom[cell] &= allowed
                    if dom[cell] == 0:
                        return False
                    changed = True
    return True


def search(dom, peers, less_than, greater_than, full):
    if not propagate(dom, peers, less_than, greater_than, full):
        return None
    # MRV: smallest domain with more than one candidate.
    best, best_size = -1, 99
    for cell, mask in enumerate(dom):
        size = bin(mask).count("1")
        if 1 < size < best_size:
            best, best_size = cell, size
            if size == 2:
                break
    if best == -1:
        return dom
    mask = dom[best]
    while mask:
        bit = mask & -mask
        mask &= mask - 1
        trial = dom[:]
        trial[best] = bit
        solved = search(trial, peers, less_than, greater_than, full)
        if solved is not None:
            return solved
    return None


def solve_puzzle(n, givens, inequalities):
    full = (1 << n) - 1
    peers = []
    for r in range(n):
        for c in range(n):
            cell_peers = [r * n + cc for cc in range(n) if cc != c]
            cell_peers += [rr * n + c for rr in range(n) if rr != r]
            peers.append(cell_peers)
    less_than = [[] for _ in range(n * n)]
    greater_than = [[] for _ in range(n * n)]
    for r1, c1, r2, c2 in inequalities:
        a, b = r1 * n + c1, r2 * n + c2
        less_than[a].append(b)
        greater_than[b].append(a)
    dom = [full] * (n * n)
    for i, value in enumerate(givens):
        if value:
            dom[i] = 1 << (value - 1)
    solved = search(dom, peers, less_than, greater_than, full)
    if solved is None:
        raise ValueError("puzzle has no solution")
    values = [mask.bit_length() for mask in solved]
    return [" ".join(str(values[r * n + c]) for c in range(n))
            for r in range(n)]


def solve_batch(text):
    numbers = list(map(int, text.split()))
    if not numbers:
        return ""
    pos = 0
    total = numbers[pos]
    pos += 1
    out_lines = []
    for _ in range(total):
        n, k = numbers[pos], numbers[pos + 1]
        pos += 2
        givens = numbers[pos:pos + n * n]
        pos += n * n
        inequalities = []
        for _ in range(k):
            inequalities.append(tuple(numbers[pos:pos + 4]))
            pos += 4
        out_lines.extend(solve_puzzle(n, givens, inequalities))
    return "\n".join(out_lines) + "\n"


def main():
    stdin_text = ""
    if not sys.stdin.isatty():
        stdin_text = sys.stdin.read()
    if stdin_text.strip():
        sys.stdout.write(solve_batch(stdin_text))
        return
    in_dir = pathlib.Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    out_dir = pathlib.Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    for source in sorted(in_dir.glob("*.in")):
        result = solve_batch(source.read_text(encoding="utf-8"))
        (out_dir / (source.stem + ".out")).write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
