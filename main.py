"""Exact 0/1 knapsack solver, optimised for speed.

Reads the single input file in the input directory (MAKEFUN_INPUT_DIR,
default /input) and writes one optimal value per case to the matching
file in the output directory (MAKEFUN_OUTPUT_DIR, default /output).

Every case is guaranteed to meet at least one of four bounds (small
n * capacity, small n * total value, n <= 30, or everything fits), so
the solver picks the cheapest exact method per case:

* everything fits          -> sum of values
* DP over capacities       -> parallel lanes packed into one big int
* DP over values           -> parallel lanes packed into one big int
* few items, huge numbers  -> Pareto frontier, meet-in-the-middle
                              if the frontier grows too large

The packed-lane DP stores one DP cell per lane of a Python big
integer.  Adding an item is a shift plus a parallel add, and the
element-wise max/min of two lane vectors is done with a guard-bit
subtraction trick, so a whole DP row update runs in C bigint code
instead of a Python loop over cells.  Lane width is a multiple of 8
bits, chosen so every cell value stays below the lane's guard bit;
that keeps all lane arithmetic free of carries/borrows between lanes.
"""

from os import environ, listdir, makedirs
from os.path import join


def lane_bits(limit):
    """Smallest multiple of 8, at least 8, with 2**(bits-1) > limit."""
    bits = (limit.bit_length() + 8) // 8 * 8
    return bits if bits >= 8 else 8


def dp_capacity(items, capacity, total_value):
    """Max value with weight <= capacity; one lane per capacity.

    Invariant: every lane value stays below the guard bit
    (lane_bits(total_value) guarantees 2**(width-1) > total_value),
    so the parallel add and the guard-bit subtraction never carry
    or borrow across lanes.
    """
    width = lane_bits(total_value)
    lanes = capacity + 1
    ones = int.from_bytes(
        (b"\x01" + bytes(width // 8 - 1)) * lanes, "little")
    guard = ones << (width - 1)
    full = (1 << (lanes * width)) - 1
    dp = 0
    for weight, value in items:
        # Lane c of cand holds dp[c-weight] + value (0 for c < weight).
        cand = ((dp + value * ones) << (weight * width)) & full
        # Guard bit of each lane of mark is set exactly where
        # dp lane >= cand lane; expand it to a full-lane mask.
        mark = ((dp | guard) - cand) & guard
        mask = mark - (mark >> (width - 1))
        dp = cand ^ ((dp ^ cand) & mask)
    return (dp >> (capacity * width)) & ((1 << width) - 1)


def dp_value(items, capacity, total_value):
    """Largest value whose minimum weight is <= capacity.

    One lane per value, holding the minimum weight achieving it
    (a large sentinel for unreachable values).
    """
    max_weight = max(weight for weight, _ in items)
    width = lane_bits(capacity + max_weight)
    lanes = total_value + 1
    ones = int.from_bytes(
        (b"\x01" + bytes(width // 8 - 1)) * lanes, "little")
    guard = ones << (width - 1)
    full = (1 << (lanes * width)) - 1
    # Sentinel: above capacity, and sentinel + any weight still fits
    # under the guard bit, so unreachable lanes never wrap or win.
    sentinel = (1 << (width - 1)) - 1 - max_weight
    dp = sentinel * ones - sentinel  # lane 0 is 0, the rest sentinel
    patterns = {}
    for weight, value in items:
        pattern = patterns.get(value)
        if pattern is None:
            # Add the weight only to lanes >= value; lanes below
            # value get the sentinel (this item cannot make them).
            add = (ones << (value * width)) & full
            low = sentinel * (ones & ((1 << (value * width)) - 1))
            pattern = patterns[value] = (add, low)
        add, low = pattern
        cand = (((dp << (value * width)) + weight * add) & full) | low
        mark = ((dp | guard) - cand) & guard
        mask = mark - (mark >> (width - 1))
        dp = dp ^ ((dp ^ cand) & mask)  # mask marks dp >= cand: take cand
    raw = dp.to_bytes(lanes * (width // 8), "little")
    step = width // 8
    for value in range(total_value, -1, -1):
        cell = int.from_bytes(raw[value * step:(value + 1) * step],
                               "little")
        if cell <= capacity:
            return value
    return 0


def frontier(items, capacity, cap=6000):
    """Pareto frontier of (weight, value) pairs, best value last.

    Returns None if the frontier exceeds cap entries, so the caller
    can fall back to meet-in-the-middle instead.
    """
    front = [(0, 0)]
    for weight, value in items:
        cand = [(w + weight, v + value) for w, v in front
                if w + weight <= capacity]
        merged = []
        i = j = 0
        best = -1
        len_front = len(front)
        len_cand = len(cand)
        while i < len_front or j < len_cand:
            if j == len_cand or (i < len_front
                                  and front[i][0] < cand[j][0]):
                pair = front[i]
                i += 1
            elif i == len_front or cand[j][0] < front[i][0]:
                pair = cand[j]
                j += 1
            else:
                pair = front[i] if front[i][1] >= cand[j][1] else cand[j]
                i += 1
                j += 1
            if pair[1] > best:
                merged.append(pair)
                best = pair[1]
        front = merged
        if len(front) > cap:
            return None
    return front[-1][1]


def meet_in_the_middle(items, capacity, total_value):
    """Split in half, enumerate subsets, prune to frontiers, sweep.

    Subsets are encoded as single ints (weight << vbits | value) so
    enumeration and sorting stay in fast integer code.
    """
    vbits = total_value.bit_length()
    vmask = (1 << vbits) - 1
    half = len(items) // 2

    def pruned(part):
        subsets = [0]
        for weight, value in part:
            delta = (weight << vbits) | value
            limit = ((capacity << vbits) | vmask) - delta
            subsets += [s + delta for s in subsets if s <= limit]
        subsets.sort()
        weights = []
        values = []
        best = -1
        for s in subsets:
            value = s & vmask
            if value > best:
                best = value
                weights.append(s >> vbits)
                values.append(value)
        return weights, values

    a_weights, a_values = pruned(items[:half])
    b_weights, b_values = pruned(items[half:])
    answer = 0
    j = len(b_weights) - 1
    for i in range(len(a_weights)):
        room = capacity - a_weights[i]
        while b_weights[j] > room:
            j -= 1
        total = a_values[i] + b_values[j]
        if total > answer:
            answer = total
    return answer


def solve_case(weights, values, capacity):
    total_weight = sum(weights)
    total_value = sum(values)
    if total_weight <= capacity:
        return total_value
    if max(weights) <= capacity and min(values) > 0:
        items = list(zip(weights, values))
    else:
        items = [(w, v) for w, v in zip(weights, values)
                 if w <= capacity and v]
        if not items:
            return 0
        total_weight = sum(w for w, _ in items)
        total_value = sum(v for _, v in items)
        if total_weight <= capacity:
            return total_value

    # With a small capacity and very many items, only the most
    # valuable floor(capacity / w) items of each weight w can ever
    # be taken together; the rest are provably useless.
    if len(items) > 4 * (capacity + 1) and capacity <= 100000:
        buckets = [[] for _ in range(capacity + 1)]
        for weight, value in items:
            buckets[weight].append(value)
        reduced = []
        for weight in range(1, capacity + 1):
            bucket = buckets[weight]
            if bucket:
                bucket.sort(reverse=True)
                reduced += [(weight, v)
                            for v in bucket[:capacity // weight]]
        items = reduced
        total_value = sum(v for _, v in items)
        total_weight = sum(w for w, _ in items)

    count = len(items)
    cap_cost = count * (capacity + 1) * lane_bits(total_value)
    val_cost = count * (total_value + 1) * lane_bits(2 * capacity)
    if count <= 34 and min(cap_cost, val_cost) > 3000000:
        # Few items but both DPs are huge: frontier / MITM territory.
        # Near-equal value densities make the frontier explode, so
        # go straight to meet-in-the-middle for those.
        if count >= 25 and capacity * 4 > total_weight:
            densities = [v / w for w, v in items]
            if max(densities) < 1.1 * min(densities):
                return meet_in_the_middle(items, capacity, total_value)
        result = frontier(items, capacity)
        if result is not None:
            return result
        return meet_in_the_middle(items, capacity, total_value)
    if cap_cost <= val_cost:
        return dp_capacity(items, capacity, total_value)
    return dp_value(items, capacity, total_value)


def main():
    input_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [name for name in listdir(input_dir)
             if not name.startswith(".")]
    name = names[0]
    with open(join(input_dir, name), "rb") as handle:
        numbers = list(map(int, handle.read().split()))

    answers = []
    pos = 1
    for _ in range(numbers[0]):
        count = numbers[pos]
        capacity = numbers[pos + 1]
        pos += 2
        weights = numbers[pos:pos + 2 * count:2]
        values = numbers[pos + 1:pos + 2 * count:2]
        pos += 2 * count
        if count == 0 or capacity == 0:
            answers.append("0")
        else:
            answers.append(str(solve_case(weights, values, capacity)))

    makedirs(output_dir, exist_ok=True)
    stem = name[:-3] if name.endswith(".in") else name.rsplit(".", 1)[0]
    with open(join(output_dir, stem + ".out"), "w") as handle:
        handle.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
