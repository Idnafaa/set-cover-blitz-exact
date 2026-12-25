"""Minimum subsets, exact, as fast as I could tune it.

Three layers.  Below: a fractional packing bound from water-filling
dual ascent, run under three rate profiles (uniform, degree-scaled,
and a fixed pseudo-random profile) keeping the strongest weights.
Above: greedy repaired by iterated local search with larger ruin
steps.  Between: a decision search for each k from the bound up,
branching on the scarcest uncovered element, trying its subsets in
order of dual weight gained, pruning on the weight still uncovered
and on reduced-cost fixing.  Forced subsets are peeled first.
"""
import math
import os


class Lcg:
    __slots__ = ("state",)

    def __init__(self, seed):
        self.state = seed & 0x7FFFFFFF or 1

    def next(self):
        self.state = (1103515245 * self.state + 12345) & 0x7FFFFFFF
        return self.state / 2147483648.0

    def shuffle(self, lst):
        for i in range(len(lst) - 1, 0, -1):
            j = int(self.next() * (i + 1))
            lst[i], lst[j] = lst[j], lst[i]


def bits_of(mask):
    out = []
    while mask:
        low = mask & -mask
        out.append(low.bit_length() - 1)
        mask ^= low
    return out


def packing_bound(u, set_elems, rates):
    """Water-filling: all live element weights rise together until
    a subset saturates and freezes its elements.  Dual feasible,
    so the total weight bounds any cover from below."""
    w = [0.0] * u
    live = [True] * u
    loads = [0.0] * len(set_elems)
    nlive = u
    while nlive:
        step = None
        for i, es in enumerate(set_elems):
            rate_sum = 0.0
            for e in es:
                if live[e]:
                    rate_sum += rates[e]
            if rate_sum:
                room = (1.0 - loads[i]) / rate_sum
                if step is None or room < step:
                    step = room
        if step is None or step <= 1e-15:
            break
        for e in range(u):
            if live[e]:
                w[e] += step * rates[e]
        for i, es in enumerate(set_elems):
            total = 0.0
            for e in es:
                total += w[e]
            loads[i] = total
            if total >= 1.0 - 1e-12:
                for e in es:
                    if live[e]:
                        live[e] = False
                        nlive -= 1
    return sum(w), w


def greedy_picked(full, masks):
    left = full
    picked = []
    while left:
        best, best_gain = None, 0
        for s in masks:
            gain = (s & left).bit_count()
            if gain > best_gain:
                best, best_gain = s, gain
        picked.append(best)
        left &= ~best
    return picked


def local_search(full, masks, start, rng, rounds):
    best = start[:]
    cur = start[:]
    for _ in range(rounds):
        if len(best) <= 1:
            break
        cand = cur[:]
        rng.shuffle(cand)
        cand = cand[3 + int(rng.next() * 3):]
        covered = 0
        for s in cand:
            covered |= s
        left = full & ~covered
        while left:
            pick, pick_key = None, -1.0
            for s in masks:
                gain = (s & left).bit_count()
                if gain:
                    key = gain * (0.65 + 0.7 * rng.next())
                    if key > pick_key:
                        pick, pick_key = s, key
            cand.append(pick)
            left &= ~pick
        i = 0
        while i < len(cand):
            rest = 0
            for j, s in enumerate(cand):
                if j != i:
                    rest |= s
            if rest == full:
                cand.pop(i)
            else:
                i += 1
        if len(cand) < len(best):
            best = cand[:]
        if len(cand) <= len(cur) or rng.next() < 0.15:
            cur = cand
    return best


def decision(full, masks, by_elem, set_elems, weights, wtotal, slack, k):
    room = k - wtotal
    cand = [[j for j in lst if slack[j] <= room + 1e-9] for lst in by_elem]
    for e in bits_of(full):
        if not cand[e]:
            return False
    scarcest = sorted(range(len(by_elem)), key=lambda e: len(cand[e]))
    failed = {}

    def search(left, r, wleft):
        if not left:
            return True
        if r == 0 or wleft > r + 1e-9:
            return False
        if left.bit_count() <= r:
            return True
        seen_r = failed.get(left)
        if seen_r is not None and seen_r >= r:
            return False
        branch = next(e for e in scarcest if left >> e & 1)
        options = []
        for j in cand[branch]:
            wgain = 0.0
            for e in set_elems[j]:
                if left >> e & 1:
                    wgain += weights[e]
            options.append((wgain, j))
        options.sort(key=lambda t: -t[0])
        tried = []
        for wgain, j in options:
            gain_mask = masks[j] & left
            if any(gain_mask | g == g for g in tried):
                continue
            tried.append(gain_mask)
            if search(left & ~masks[j], r - 1, wleft - wgain):
                return True
        if failed.get(left, -1) < r:
            failed[left] = r
        return False

    return search(full, k, wtotal)


def solve_one(u, masks):
    full = (1 << u) - 1
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    if not full:
        return 0
    masks = list({m for m in masks if m})
    # Peel forced subsets (sole holder of some element), repeatedly.
    base = 0
    left = full
    while left:
        count = [0] * u
        holder = [0] * u
        for m in masks:
            for e in bits_of(m & left):
                count[e] += 1
                holder[e] = m
        forced = {holder[e] for e in bits_of(left) if count[e] == 1}
        if not forced:
            break
        base += len(forced)
        for m in forced:
            left &= ~m
    if not left:
        return base
    masks = list({m & left for m in masks if m & left})
    masks.sort(key=lambda m: -m.bit_count())
    kept = []
    for m in masks:
        if not any(m | k == k for k in kept):
            kept.append(m)
    masks = kept
    # Remap surviving elements to a compact range.
    elems = bits_of(left)
    remap = {e: i for i, e in enumerate(elems)}
    compact = []
    for m in masks:
        nm = 0
        for e in bits_of(m):
            nm |= 1 << remap[e]
        compact.append(nm)
    masks = compact
    u = len(elems)
    full = (1 << u) - 1
    set_elems = [bits_of(m) for m in masks]
    picked = greedy_picked(full, masks)
    ub = len(picked)
    if ub == 1:
        return base + 1
    deg = [0] * u
    for es in set_elems:
        for e in es:
            deg[e] += 1
    rng_rates = Lcg(424242)
    profiles = [
        [1.0] * u,
        [math.sqrt(deg[e] or 1) for e in range(u)],
        [0.6 + 0.8 * rng_rates.next() for _ in range(u)],
    ]
    wtotal, weights = packing_bound(u, set_elems, profiles[0])
    lb = math.ceil(wtotal - 1e-9)
    for rates in profiles[1:]:
        if lb >= ub:
            break
        alt_total, alt_w = packing_bound(u, set_elems, rates)
        if alt_total > wtotal:
            wtotal, weights = alt_total, alt_w
            lb = math.ceil(wtotal - 1e-9)
    if lb >= ub:
        return base + ub
    better = local_search(full, masks, picked, Lcg(987654321), 35)
    ub = min(ub, len(better))
    if lb >= ub:
        return base + ub
    slack = []
    for es in set_elems:
        load = 0.0
        for e in es:
            load += weights[e]
        slack.append(1.0 - load)
    by_elem = [[] for _ in range(u)]
    for idx, es in enumerate(set_elems):
        for e in es:
            by_elem[e].append(idx)
    for k in range(lb, ub):
        if decision(full, masks, by_elem, set_elems, weights,
                    wtotal, slack, k):
            return base + k
    return base + ub


POW2 = [1 << i for i in range(40)]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    answers = []
    pos = 1
    for _ in range(nums[0]):
        u, mcount = nums[pos], nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(mcount):
            k = nums[pos]
            pos += 1
            masks.append(sum(map(POW2.__getitem__, nums[pos:pos + k])))
            pos += k
        answers.append(str(solve_one(u, masks)))
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
