"""Warehouse correction replay."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
import json
from random import Random
import sys


WIDTHS = (84, 20, 124, 60, 20, 20, 60)
OUTPUT_WIDTHS = (132, 64, 20, 64)


def unpack(number, widths=WIDTHS):
    for width in widths:
        modulus = 1 << width
        sign = modulus >> 1
        field = ((number + sign) & (modulus - 1)) - sign
        yield field
        number = (number - field) >> width


class Totals:
    """Fenwick tree on SKU, with a compressed day index inside each node."""

    def __init__(self, endpoints):
        self.size = len(endpoints)
        self.days = [[] for _ in range(self.size + 1)]
        for i, days in enumerate(endpoints, 1):
            while i <= self.size:
                self.days[i].extend(days)
                i += i & -i
        self.days = [sorted(set(days)) for days in self.days]
        self.nodes = [[0] * (len(days) + 1) for days in self.days]

    def record(self, sku, day, amount, present, changes, drift=0):
        # Store both the step and its antiderivative's constant term.
        if not (amount or present or changes or drift):
            return
        packed = (amount + (present << 84) - (day * amount << 104)
                  - (day * present << 228) + (changes << 288) + (drift << 308) - (day * drift << 328))
        i = sku + 1
        while i <= self.size:
            values = self.nodes[i]
            j = bisect_left(self.days[i], day) + 1
            while j < len(values):
                values[j] += packed
                j += j & -j
            i += i & -i

    def prefix(self, i, day, locate):
        total = 0
        while i:
            values = self.nodes[i]
            j = locate(self.days[i], day)
            while j:
                total += values[j]
                j -= j & -j
            i -= i & -i
        return total


def paint(index, sku, days, boundaries, bits, left, right, value):
    below = bits & ((1 << left) - 1)
    prior = boundaries[below.bit_length() - 1] if below else None
    through = bits & ((2 << right) - 1)
    after = boundaries[through.bit_length() - 1] if through else None

    def transition(position, old, new, sign):
        index.record(sku, days[position], sign * ((new or 0) - (old or 0)),
                     sign * ((new is not None) - (old is not None)), sign)

    expired = through ^ below
    old = prior
    while expired:
        bit = expired & -expired
        position = bit.bit_length() - 1
        new = boundaries[position]
        transition(position, old, new, -1)
        old = new
        expired ^= bit

    bits ^= through ^ below
    for position, old, new in ((left, prior, value), (right, value, after)):
        if old != new:
            transition(position, old, new, 1)
            boundaries[position] = new
            bits |= 1 << position
    return bits


def split(tree, boundary):
    if tree is None:
        return None, None
    key, amount, priority, left, right = tree
    if key < boundary:
        kept, other = split(right, boundary)
        return (key, amount, priority, left, kept), other
    other, kept = split(left, boundary)
    return other, (key, amount, priority, kept, right)


def join(left, right):
    if left is None or right is None:
        return left if right is None else right
    if left[2] < right[2]:
        return (*left[:4], join(left[4], right))
    return (*right[:3], join(left, right[3]), right[4])


def cells(tree):
    if tree is not None:
        key, amount, _, left, right = tree
        yield from cells(left)
        yield key, amount
        yield from cells(right)


def at(tree, day):
    value = None
    while tree is not None:
        key, amount, _, left, right = tree
        if key <= day:
            value, tree = amount, right
        else:
            tree = left
    return value


def slot(tree, i, width, replacement=None):
    if width == 1:
        return tree if replacement is None else replacement[0]
    left, right = tree if tree is not None else (None, None)
    half = width // 2
    if i < half:
        new = slot(left, i, half, replacement)
        return new if replacement is None else (new, right)
    new = slot(right, i-half, width-half, replacement)
    return new if replacement is None else (left, new)


def prepare_archive(corrections, versions, sku_index, endpoints, audit):
    parents = dict(versions)
    children, batches, edges = defaultdict(list), defaultdict(list), defaultdict(list)
    requires = {v: {p} if p is not None else set() for v, p in versions}
    for v, p in versions:
        children[p].append(v)
    for row in corrections:
        batches[row[0]].append(row)
        if len(row) == 8:
            requires[row[0]].add(row[6])
    for v, sources in requires.items():
        for source in sources:
            edges[source].append(v)
    ready = [v for v, sources in requires.items() if not sources]
    roots, deltas = {None: None}, defaultdict(list)
    consumers = {v: len(edges[v]) for v,p in versions}
    root = children[None][0]
    width = len(sku_index)
    rng = Random(155932)
    while ready:
        version = ready.pop()
        state = roots[parents[version]]
        for _, sku, start, stop, value, *op in batches[version]:
            k = sku_index[sku]
            timeline = slot(state, k, width)
            left, remainder = split(timeline, start)
            removed, right = split(remainder, stop+1)
            before, after = at(left, start), at(timeline, stop)
            old = list(cells(removed))
            if op == ["add"]:
                current = at(timeline, start)
                inside = [(start, current)] + [(pos, amt) for pos, amt in old if start < pos < stop]
                inside = [(pos, amt + value if amt is not None else None) for pos, amt in inside]
            elif op:
                source_start = op[0]
                source_state = roots[op[1]] if len(op) == 3 else state
                source = slot(source_state, sku_index[value], width) if value in sku_index else None
                _, tail = split(source, source_start+1)
                section, _ = split(tail, source_start+stop-start)
                inside = [(start, at(source, source_start))]
                inside.extend((pos+start-source_start, amt) for pos, amt in cells(section))
            else:
                inside = [(start, value)]
            replacement, previous = [], before
            middle = None
            for pos, amt in inside + [(stop, after)]:
                if amt != previous:
                    replacement.append((pos, amt))
                    middle = join(middle, (pos, amt, rng.getrandbits(64), None, None))
                previous = amt
            for sign, changes in ((-1, old), (1, replacement)):
                previous = before
                for pos, amt in changes:
                    endpoints[k].add(pos)
                    deltas[version].append((k, pos, sign*((amt or 0)-(previous or 0)),
                                            sign*((amt is not None)-(previous is not None)), sign))
                    previous = amt
            updated = join(join(left, middle), right)
            if audit and version != root:
                original = slot(roots[root], k, width)
                _, baseline = split(original, start)
                baseline, _ = split(baseline, stop)
                cuts = {start, stop} | {pos for pos,_ in old + replacement + list(cells(baseline))}
                previous = 0
                for pos in sorted(cuts):
                    base = at(original, pos)
                    difference = ((at(updated, pos) != base) - (at(timeline, pos) != base)
                                  if pos < stop else 0)
                    if difference != previous:
                        endpoints[k].add(pos)
                        deltas[version].append((k,pos,0,0,0,difference-previous))
                    previous = difference
            state = slot(state, k, width, (updated,))
        roots[version] = state
        dependencies = {parents[version]} | {row[6] for row in batches[version] if len(row) == 8}
        for source in dependencies - {None}:
            consumers[source] -= 1
            if not consumers[source] and source != root:
                del roots[source]
        if not consumers[version] and version != root:
            del roots[version]
        for dependent in edges[version]:
            requires[dependent].remove(version)
            if not requires[dependent]:
                ready.append(dependent)
    schedule = []
    stack = [(children[None][0], 1)]
    while stack:
        version, sign = stack.pop()
        schedule.append((version, sign))
        if sign == 1:
            stack.append((version, -1))
            stack.extend((child, 1) for child in children[version])
    return schedule, deltas


def replay(corrections, requests, versions=None, results=None, order=None):
    corrections = [row for row in corrections if row[2] < row[3]]
    initial = results is None
    if initial:
        results = [0] * len(requests)
        if versions is None:
            order = sorted(range(len(requests)), key=lambda i: requests[i][0])
    if versions is None and initial and len(corrections) > 15000:
        corrections.sort(key=lambda row: row[1])
        start = 0
        while start < len(corrections):
            stop = min(len(corrections), start + 15000)
            while start < stop < len(corrections) and corrections[stop-1][1] == corrections[stop][1]:
                stop -= 1
            if stop == start:
                while stop < len(corrections) and corrections[stop][1] == corrections[start][1]:
                    stop += 1
            shard = corrections[start:stop]
            corrections[start:stop] = [None] * len(shard)
            replay(shard, requests, None, results, order)
            del shard
            start = stop
        return results
    if versions is None:
        corrections.sort(key=lambda row: row[0])
    skus = sorted({row[1] for row in corrections})
    sku_index = {sku: i for i, sku in enumerate(skus)}
    endpoints = [set() for _ in skus]
    if versions is None:
        for _, sku, left, right, _ in corrections:
            endpoints[sku_index[sku]].update((left, right))
    else:
        schedule, deltas = prepare_archive(corrections, versions, sku_index, endpoints,
                                           any(len(row) == 6 for row in requests))
    endpoints = [sorted(days) for days in endpoints]
    totals = Totals(endpoints)
    states = [[None] * len(days) for days in endpoints]
    masks = [0] * len(skus)
    def answer(i):
        _, first_sku, stop_sku, start, stop, *audit = requests[i]
        if first_sku == stop_sku or start == stop:
            return
        lo, hi = bisect_left(skus, first_sku), bisect_left(skus, stop_sku)
        if lo == hi:
            return
        upper = totals.prefix(hi, stop, bisect_left) - totals.prefix(lo, stop, bisect_left)
        lower = totals.prefix(hi, start, bisect_right) - totals.prefix(lo, start, bisect_right)
        a, b, c, d, e, u, v = unpack(upper)
        f, g, h, j, k, x, y = unpack(lower)
        amount = a*stop+c-f*start-h
        present = b*stop+d-g*start-j
        drift = u*stop+v-x*start-y if audit else 0
        results[i] += amount + (present << 132) + ((e-k) << 196) + (drift << 216)

    if versions is None:
        cursor = 0
        for i in order:
            while cursor < len(corrections) and corrections[cursor][0] <= requests[i][0]:
                _, sku, left, right, value = corrections[cursor]
                k = sku_index[sku]
                days = endpoints[k]
                masks[k] = paint(totals, k, days, states[k], masks[k],
                                 bisect_left(days, left), bisect_left(days, right), value)
                cursor += 1
            answer(i)
    else:
        queries = defaultdict(list)
        for i, row in enumerate(requests):
            queries[row[0]].append(i)
        for version, sign in schedule:
            for k, day, *fields in deltas[version]:
                totals.record(k, day, *(sign*field for field in fields))
            if sign == 1:
                for i in queries[version]:
                    answer(i)
    return results


def main():
    with open(sys.argv[1], encoding="utf-8") as stream:
        document = json.load(stream)
    results = replay(document.pop("corrections"), document["requests"], document.get("versions"))
    with open(sys.argv[2], "w", encoding="utf-8") as stream:
        stream.write("[")
        for i, (request, result) in enumerate(zip(document["requests"], results)):
            if i:
                stream.write(",")
            fields = list(unpack(result, OUTPUT_WIDTHS))
            stream.write(json.dumps(fields[:len(request)-2], separators=(",", ":")))
        stream.write("]")


if __name__ == "__main__":
    main()
