"""Independent coordinate-cell and closed-form reconciliation checks."""
import random


def direct(document):
    ledger = document["corrections"]
    answers = []
    for cutoff, lo, hi, start, stop in document["requests"]:
        groups = {}
        for rank, (commit, sku, left, right, amount) in enumerate(ledger):
            left, right = max(left, start), min(right, stop)
            if lo <= sku < hi and commit <= cutoff and left < right:
                groups.setdefault(sku, []).append((commit, rank, left, right, amount))
        total = count = changes = 0
        for rows in groups.values():
            days = sorted({start, stop} | {day for row in rows for day in row[2:4]})
            previous = None
            for left, right in zip(days, days[1:]):
                matching = [row for row in rows if row[2] <= left < row[3]]
                current = max(matching)[4] if matching else None
                if current is not None:
                    total += (right-left)*current
                    count += right-left
                if left != start and current != previous:
                    changes += 1
                previous = current
        answers.append([total, count, changes])
    return answers


def small():
    limit = 10**12
    yield "wide-exact", {
        "corrections": [[0, -1, -limit, limit, limit], [0, 1, -limit, limit, -limit+5],
                        [1, -1, -2, 4, None], [1, 1, 0, 4, 0], [2, 1, -1, 0, 0]],
        "requests": [[commit, lo, hi, left, right] for commit in (-1, 0, 1, 2)
                     for lo, hi in ((-1, 1), (-5, 5), (1, 2), (0, 0))
                     for left, right in ((-limit, limit), (-2, 4), (0, 1), (4, 4))],
    }
    yield "none", {"corrections": [], "requests": [[0,-1,1,-1,1]]}
    yield "no-requests", {"corrections": [[0,1,0,1,2]], "requests": []}
    for seed in range(24):
        rng = random.Random(534923 + seed)
        rows = []
        for _ in range(rng.randint(15, 85)):
            left, right = sorted(rng.choices(range(-12, 18), k=2))
            rows.append([rng.randrange(-2, 7), rng.randrange(-5, 6), left, right,
                         rng.choice([None, 0, 0, -2, 1, 5, -10**12])])
        reqs = []
        for _ in range(36):
            lo, hi = sorted(rng.choices(range(-7, 8), k=2))
            left, right = sorted(rng.choices(range(-15, 21), k=2))
            reqs.append([rng.randrange(-3, 9), lo, hi, left, right])
        yield f"ledger-{seed:02}", {"corrections": rows, "requests": reqs}


# SKU 2*j has a translated copy of one pattern. Four commit phases replace
# the pattern. The reference implementation does not assume any such structure.
PATTERNS = (
    (),
    ((-310, 470, 10**12),),
    ((-310, -163, 10**12), (-163, 215, 0), (215, 470, 10**12)),
    ((-310, -163, 10**12), (-20, 215, 0), (215, 470, 10**12)),
    ((-310, -163, 10**12), (-20, 9, 0), (9, 323, -999999999995),
     (323, 470, 10**12)),
)
UPDATES = ((-310, 470, 10**12), (-163, 215, 0), (-163, -20, None),
           (9, 323, -999999999995))


def phase_stress():
    n = 30000
    rng = random.Random(7395527)
    rows = [[phase*n+j, 2*j, 2*j+left, 2*j+right, val]
            for phase, (left,right,val) in enumerate(UPDATES) for j in range(n)]
    rng.shuffle(rows)

    def ramp(day, offset, low, high):
        # Sum max(0, day - (2*j + offset)) over low <= j < high.
        stop = max(low, min(high, (day-offset+1)//2))
        return (stop-low)*(day-offset-(stop+low-1))

    requests, answers = [], []
    for _ in range(120000):
        cutoff = rng.randrange(-n//4, 4*n+n//4)
        lo, hi = sorted(rng.choices(range(-50, 2*n+70), k=2))
        left, right = sorted(rng.choices(range(-350, 2*n+500), k=2))
        requests.append([cutoff, lo, hi, left, right])
        low, high = min(n,max(0,(lo+1)//2)), min(n,max(0,(hi+1)//2))
        total = count = changes = 0
        if left == right:
            answers.append([0, 0, 0])
            continue
        for phase in range(1, 5):
            a = low if phase == 4 else max(low, min(n, cutoff-phase*n+1))
            b = min(high, max(0, cutoff-(phase-1)*n+1))
            if a >= b:
                continue
            pattern = PATTERNS[phase]
            boundaries = {p for s,e,_ in pattern for p in (s,e)}
            for s, e, val in pattern:
                duration = ramp(right,s,a,b)-ramp(right,e,a,b)-ramp(left,s,a,b)+ramp(left,e,a,b)
                total += duration*val
                count += duration
            for day in boundaries:
                changes += max(0, min(b,(right-day+1)//2) - max(a,(left-day)//2+1))
        answers.append([total, count, changes])
    return {"corrections": rows, "requests": requests}, answers


def erase_stress():
    n = 119999
    rows = [[i, 0, 3*i, 3*i+2, 5] for i in range(n)]
    rows.append([n, 0, 0, 3*n, None])
    requests = [[i,-1,1,-10**12,10**12] for i in range(n+1)]
    answers = [[10*(i+1),2*(i+1),2*(i+1)] for i in range(n)] + [[0,0,0]]
    return {"corrections": rows[::-1], "requests": requests[::-1]}, answers[::-1]


def distinct_skus():
    n = 120000
    rows = [[i, i, 2*i, 2*i+1, (-1 if i % 2 else 1)*10**12] for i in range(n)]
    random.Random(19940074).shuffle(rows)
    requests, answers = [], []
    for i in range(n):
        cutoff, lo, hi = n - i % 4096, i//3, n - i//7
        start, stop = i, 2*n - i//2
        requests.append([cutoff, lo, hi, start, stop])
        ceiling = min(hi, cutoff+1)
        lower = max(lo, (start+1)//2)
        count = max(0, min(ceiling, (stop+1)//2) - lower)
        amount = (count % 2) * (-1 if lower % 2 else 1) * 10**12
        changes = sum(max(0, min(ceiling, (stop-offset+1)//2)
                            - max(lo, (start-offset)//2+1)) for offset in (0, 1))
        answers.append([amount, count, changes])
    return {"corrections": rows, "requests": requests}, answers


def direct_branches(document):
    parents = dict(document["versions"])
    answers = []
    for version, lo, hi, start, stop in document["requests"]:
        chain = []
        while version is not None:
            chain.append(version)
            version = parents[version]
        per_sku = {}
        for v in reversed(chain):
            for row in document["corrections"]:
                _, sku, a, b, *_ = row
                if row[0] == v and lo <= sku < hi and max(start,a) < min(stop,b):
                    per_sku.setdefault(sku, []).append(row)
        amount = present = changes = 0
        for events in per_sku.values():
            points = {start, stop}
            for _, _, a, b, *_ in events:
                points.update((max(start, a), min(stop, b)))
            days = sorted(points)
            previous = None
            for a, b in zip(days, days[1:]):
                current = None
                for _, _, left, right, value, *op in events:
                    if left <= a < right:
                        if not op:
                            current = value
                        elif current is not None:
                            current += value
                if current is not None:
                    amount += current*(b-a)
                    present += b-a
                changes += a > start and current != previous
                previous = current
        answers.append([amount, present, changes])
    return answers


def branches():
    for seed in range(15):
        rng = random.Random(910593 + seed)
        ids = rng.sample(range(-900, 900), 30)
        rows = [[v, None if i == 0 else rng.choice(ids[:i])] for i, v in enumerate(ids)]
        rng.shuffle(rows)
        corrections = []
        for _ in range(110):
            left, right = sorted(rng.choices(range(-12, 14), k=2))
            fixed = [rng.choice(ids), rng.randrange(-4, 5), left, right]
            if rng.randrange(2):
                corrections.append(fixed + [rng.choice((0, -7, 7, 10**12)), "add"])
            else:
                corrections.append(fixed + [rng.choice((None, 0, -7, 7, 10**12))])
        requests = []
        for v in ids:
            lo, hi = sorted(rng.choices(range(-5, 7), k=2))
            left, right = sorted(rng.choices(range(-14, 16), k=2))
            requests.extend(([v, lo, hi, left, right], [v, -6, 6, -14, 16]))
        rng.shuffle(requests)
        yield f"branch-{seed:02}", {"versions": rows, "corrections": corrections, "requests": requests}


def comb_stress():
    size = 13333
    root = 10**12
    rng = random.Random(354444)
    versions, rows = [[root, None]], []
    requests, answers = [], []

    def count_ranks(lo, hi, left, right, start, count):
        amount = present = changes = 0
        for offset in (0, 1):
            a, b = max(lo, (left-offset+1)//2, start), min(hi, (right-offset+1)//2, start+count)
            lived = max(0, b-a)
            present += lived
            amount += (lived % 2)*(-1 if a % 2 else 1)*10**12
        for offset in (0, 2):
            a, b = max(lo, (left-offset)//2+1, start), min(hi, (right-offset+1)//2, start+count)
            changes += max(0, b-a)
        return amount, present, changes

    for i in range(size):
        trunk, sibling = -i-1, 3*i+1
        parent = -i if i else root
        versions.extend(([trunk, parent], [sibling, parent]))
        rows.extend(([trunk, i, 2*i, 2*i+2, (-1 if i % 2 else 1)*10**12],
                     [sibling, i, 2*i, 2*i+2, 0]))
        if i:
            rows.append([sibling, i-1, 2*i-2, 2*i, None])
        for version in (trunk, sibling):
            lo, hi = i//3, size - i//5
            left, right = sorted((rng.randrange(-10, 2*size+20), 2*i+1))
            if left == right:
                right += 1
            requests.append([version, lo, hi, left, right])
            if version == trunk:
                answers.append(list(count_ranks(lo, hi, left, right, 0, i+1)))
            else:
                a, p, c = count_ranks(lo, hi, left, right, 0, max(0,i-1))
                _, new_p, new_c = count_ranks(lo, hi, left, right, i, 1)
                answers.append([a, p+new_p, c+new_c])
    rng.shuffle(versions)
    rng.shuffle(rows)
    return {"versions": versions, "corrections": rows, "requests": requests}, answers


def adjustment_stress():
    n = 20000
    versions = [[-1, None]] + [[j, -1] for j in range(n)]
    rows = [[-1, 0, j*3, j*3+2, 10**12] for j in range(n)]
    requests, answers = [], []
    for j in range(n):
        stop = min(n,j+5)
        rows.append([j, 0, j*3+1, stop*3-1, -10**12, "add"])
        requests.extend(([j, -2, 2, -1, 3*n], [j, 0, 1, j*3+1, stop*3-1]))
        affected = 2*(stop-j)-1
        answers.extend(([(2*n-affected)*10**12,2*n,2*n+1],
                        [0,affected,2*(stop-j-1)]))
    rng = random.Random(729944)
    rng.shuffle(rows)
    rng.shuffle(versions)
    return {"versions": versions, "corrections": rows, "requests": requests}, answers


def accumulated_stock():
    n, scale = 40000, 10**12
    start, stop = -scale + 1, scale - 1
    versions = [[-i, -i+1 if i else None] for i in range(n)]
    rows = [[0, 0, start, stop, scale]]
    rows.extend([-i, 0, start, stop, scale, "add"] for i in range(1,n))
    requests, answers = [], []
    for i in range(n-1,-1,-1):
        left, right = (-scale, scale) if i % 2 else (start, 0)
        span = min(right, stop) - max(left, start)
        requests.append([-i, -1, 1, left, right])
        answers.append([(i+1)*scale*span, span, 2 if i % 2 else 0])
    return {"versions": versions[::-1], "corrections": rows[::-1], "requests": requests}, answers


def direct_copy(document):
    parents = dict(document["versions"])
    answers = []
    for version, low_sku, high_sku, low_day, high_day in document["requests"]:
        chain = []
        while version is not None:
            chain.append(version)
            version = parents[version]
        snapshot = {}
        for active in reversed(chain):
            for v, sku, start, stop, value, *op in document["corrections"]:
                if v != active:
                    continue
                target = snapshot.setdefault(sku, {})
                if len(op) == 2:
                    source = snapshot.get(value, {})
                    incoming = [source.get(op[0]+i) for i in range(stop-start)]
                else:
                    incoming = [target[day] + value if day in target else None
                                for day in range(start, stop)] if op else [value]*(stop-start)
                for day, amount in zip(range(start, stop), incoming):
                    if amount is None:
                        target.pop(day, None)
                    else:
                        target[day] = amount
        total = present = changes = 0
        for sku, days in snapshot.items():
            if low_sku <= sku < high_sku:
                inside = {day: amount for day, amount in days.items() if low_day <= day < high_day}
                total += sum(inside.values())
                present += len(inside)
                edges = set(inside) | {day+1 for day in inside}
                changes += sum(inside.get(day-1) != inside.get(day) for day in edges
                               if low_day < day < high_day)
        answers.append([total, present, changes])
    return answers


def copy_cases():
    for seed in range(12):
        rng = random.Random(2512573 + seed)
        ids = rng.sample(range(-700, 700), 16)
        versions = [[v, None if i == 0 else rng.choice(ids[:i])] for i,v in enumerate(ids)]
        rows = []
        for _ in range(70):
            start, stop = sorted(rng.choices(range(-17, 18), k=2))
            root = [rng.choice(ids), rng.randrange(-2, 4), start, stop]
            op = rng.randrange(4)
            if op == 0:
                rows.append(root+[rng.choice((None, 0, -10**12, 7))])
            elif op == 1:
                rows.append(root+[rng.choice((-7, 0, 7)), "add"])
            else:
                rows.append(root+[rng.randrange(-2, 5), rng.randrange(-21, 22), "copy"])
        requests = [[v,-3,5,-22,24] for v in ids]
        requests += [[v,-1,2,-6,9] for v in ids]
        rng.shuffle(versions)
        rng.shuffle(requests)
        yield f"derived-copy-{seed:02}", {"versions":versions,"corrections":rows,"requests":requests}

    billion = 10**12
    yield "copy-across-epoch", {
        "versions":[[0,4],[4,None],[-3,4],[1,0]],
        "corrections":[[4,-1,-billion,-billion+3,billion],
                       [0,1,billion-9,billion-3,-1,-billion,"copy"],
                       [1,1,billion-7,billion-2,1,billion-9,"copy"],
                       [1,-1,-billion+1,-billion+7,1,billion-8,"copy"],
                       [-3,1,billion-9,billion-1,7,-billion,"copy"]],
        "requests":[[i,-2,2,-billion,billion] for i in (4,0,1,-3)],
    }


def copy_stress():
    n, epoch, amount = 10000, 10**12, 10**12
    versions = [[-1,None]]+[[j,-1] for j in range(n)]
    rows = [[-1, 0, j*3, j*3+2, amount] for j in range(n)]
    requests, answers = [], []
    for j in range(n):
        target = -epoch + j*5 + 1
        rows.append([j, 0, target, target+5, 0, j*3+1, "copy"])
        requests.extend(([j,-1,1,-epoch,epoch], [j,0,1,target,target+5]))
        copied = 3 if j+1 < n else 1
        handoffs = 3 if j+1 < n else 1
        answers.extend(([(2*n+copied)*amount,2*n+copied,2*n+handoffs+1],
                        [copied*amount,copied,handoffs]))
    rng = random.Random(298345)
    rng.shuffle(versions)
    rng.shuffle(rows)
    return {"versions":versions,"corrections":rows,"requests":requests}, answers


def archived_small(document):
    parents = dict(document["versions"])
    snapshots = {}
    ledger = document["corrections"]

    def snapshot(version):
        if version is None:
            return {}
        if version in snapshots:
            return snapshots[version]
        state = snapshot(parents[version]).copy()
        for v, sku, start, stop, value, *op in ledger:
            if v != version:
                continue
            source = snapshot(op[1]) if len(op) == 3 else state
            received = []
            for i in range(stop-start):
                old = state.get((sku,start+i))
                if not op:
                    received.append(value)
                elif op == ["add"]:
                    received.append(None if old is None else old+value)
                else:
                    received.append(source.get((value,op[0]+i)))
            for i,new in enumerate(received):
                if new is None:
                    state.pop((sku,start+i), None)
                else:
                    state[sku,start+i] = new
        snapshots[version] = state
        return state

    answers = []
    for v, lo, hi, start, stop, *audit in document["requests"]:
        inside = {(sku,day): amt for (sku,day),amt in snapshot(v).items()
                  if lo <= sku < hi and start <= day < stop}
        points = set(inside) | {(sku,day+1) for sku,day in inside}
        changes = sum(inside.get((sku,day-1)) != inside.get((sku,day))
                      for sku,day in points if start < day < stop)
        answer = [sum(inside.values()),len(inside),changes]
        if audit:
            baseline = snapshot(next(v for v,p in parents.items() if p is None))
            former = {key: value for key,value in baseline.items()
                      if lo <= key[0] < hi and start <= key[1] < stop}
            answer.append(sum(inside.get(key) != former.get(key) for key in set(inside) | set(former)))
        answers.append(answer)
    return answers


def archived_cases():
    for seed in range(10):
        rng = random.Random(440087 + seed)
        ids = rng.sample(range(-1000,1000), 20)
        versions = [[v, None if not i else rng.choice(ids[:i])] for i,v in enumerate(ids)]
        earlier = {v:ids[:i] for i,v in enumerate(ids)}
        rows = []
        for _ in range(90):
            v = rng.choice(ids)
            lo,hi = sorted(rng.choices(range(-12,15),k=2))
            base = [v,rng.randrange(-3,4),lo,hi]
            op = rng.randrange(5)
            if op < 2 and earlier[v]:
                rows.append(base+[rng.randrange(-3,5),rng.randrange(-15,16),
                                  rng.choice(earlier[v]),"copy-at"])
            elif op == 2:
                rows.append(base+[rng.randrange(-3,5),rng.randrange(-15,16),"copy"])
            elif op == 3:
                rows.append(base+[rng.choice((-5,0,1,10**12)),"add"])
            else:
                rows.append(base+[rng.choice((None,-7,0,10**12))])
        rng.shuffle(versions)
        requests = [[v,-3,5,-18,18,"drift"] for v in ids]+[[v,-1,2,-6,8] for v in ids]
        rng.shuffle(requests)
        yield f"archive-{seed:02}", {"versions":versions,"corrections":rows,"requests":requests}


def archived_ladder():
    count = 2999
    root = -10**12
    left = right = root
    versions = [[root,None]]
    rows = [[root,1,0,2,2],[root,2,0,2,2]]
    requests, expected = [], []
    for i in range(1,count+1):
        a, b, day = i, -i, 3*i
        versions.extend(([a,left],[b,right]))
        rows.extend(([a,1,day,day+2,2,day-3,right,"copy-at"],
                     [a,1,day,day+2,3,"add"],
                     [b,2,day,day+2,1,day,a,"copy-at"],
                     [b,2,day,day+2,-1,"add"]))
        for version, delta in ((a,3),(b,2)):
            requests.extend(([version,0,3,-1,3*count+3,"drift"],[version,0,3,day,day+1,"drift"]))
            expected.extend(([8+2*i*(i+1)+2*delta*i,2*(i+2),2*(i+2),2*i],
                             [2*i+delta,1,0,1]))
        left,right = a,b
    rng = random.Random(292240)
    rng.shuffle(versions)
    # Preserve input order within transactions while mixing their positions.
    batches = [rows[:2]] + [rows[j:j+2] for j in range(2,len(rows),2)]
    rng.shuffle(batches)
    return {"versions":versions,"corrections":[row for batch in batches for row in batch],
            "requests":requests}, expected


def drift_resets():
    n = 4000
    base = -10**12 + 1
    head = [[-1,0,base+5*i,base+5*i+3,(i%2)*10**12] for i in range(n)]
    versions = [[-1,None]] + [[i,-1] for i in range(n)]
    corrections, requests, expected = head[:], [], []
    for i in range(n-1,-1,-1):
        left = base+5*i
        corrections.extend(([i,0,left+1,left+4,1,"add"], [i,0,left+2,left+3,-1,"add"]))
        requests.extend(([i,-1,1,-10**12,10**12,"drift"], [i,-1,1,left+1,left+3,"drift"]))
        expected.extend(([3*(n//2)*10**12+1, 3*n, 2*n+2, 1],
                         [2*(i%2)*10**12+1, 2, 1, 1]))
    return {"versions":versions[::-1],"corrections":corrections,"requests":requests}, expected


def permuted_epochs():
    """Independent day sweep: commit eligibility reduces to a lower SKU bound."""
    n = 120000
    rng = random.Random(593728)
    order = list(range(n))
    rng.shuffle(order)
    unit = 1 << 20
    amount = [(-1 if j % 3 else 1)*10**12 for j in range(n)]
    rows = [[n-sku, sku, 2*rank, 2*rank+1, amount[sku]] for rank,sku in enumerate(order)]
    rng.shuffle(rows)
    requests, probes, expected = [], [], [[0,0,0] for _ in range(n)]
    for i in range(n):
        cutoff = rng.randint(n//2,n)
        lo, hi = sorted(rng.choices(range(n+1),k=2))
        start, stop = sorted(rng.choices(range(-20,2*n+20),k=2))
        requests.append([cutoff,lo,hi,start,stop])
        lo = max(lo,n-cutoff)
        if lo >= hi or start == stop:
            continue
        probes.extend(((stop,lo,hi,i,1,1),(start,lo,hi,i,-1,-1),
                       (stop-1,lo,hi,i,0,1),(start+1,lo,hi,i,0,-1)))
    nodes = [0]*(n+1)

    def prefix(i):
        total = 0
        while i:
            total += nodes[i]
            i -= i & -i
        return total

    rank = 0
    for day, lo, hi, i, lived, changed in sorted(probes):
        while rank < n and 2*rank < day:
            sku = order[rank]
            event = amount[sku]*unit+1
            j = sku+1
            while j <= n:
                nodes[j] += event
                j += j & -j
            rank += 1
        total, count = divmod(prefix(hi)-prefix(lo),unit)
        result = expected[i]
        result[0] += lived*total
        result[1] += lived*count
        result[2] += changed*count
    return {"corrections":rows,"requests":requests},expected


def wide_encoded_epochs():
    # Adding constants to each axis leaves membership, lengths and values unchanged.
    document, expected = permuted_epochs()
    offset = 900_000_000_000
    for row in document["corrections"]:
        row[0] += offset
        row[1] -= offset
        row[2] += offset
        row[3] += offset
    for row in document["requests"]:
        row[0] += offset
        row[1] -= offset
        row[2] -= offset
        row[3] += offset
        row[4] += offset
    return document, expected
