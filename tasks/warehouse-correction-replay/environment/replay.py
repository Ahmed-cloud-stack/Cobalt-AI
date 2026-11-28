"""Warehouse correction replay."""
import json
import sys


def replay(corrections, requests):
    ordered = sorted(enumerate(corrections), key=lambda item: (item[1][0], item[0]))
    results = []
    for cutoff, first_sku, stop_sku, first_day, stop_day in requests:
        visible = {}
        for _, (commit, sku, start, end, amount) in ordered:
            if commit >= cutoff:
                break
            if first_sku <= sku <= stop_sku:
                state = visible.setdefault(sku, {})
                for day in range(max(start, first_day), min(end, stop_day)):
                    state[day] = amount
        total = count = changes = 0
        for state in visible.values():
            previous = None
            for day in range(first_day, stop_day):
                amount = state.get(day)
                if amount is not None:
                    total += amount
                    count += 1
                changes += day > first_day and amount != previous
                previous = amount
        results.append([total, count, changes])
    return results


def main():
    with open(sys.argv[1], encoding="utf-8") as stream:
        document = json.load(stream)
    results = replay(document["corrections"], document["requests"])
    with open(sys.argv[2], "w", encoding="utf-8") as stream:
        json.dump(results, stream, separators=(",", ":"))


if __name__ == "__main__":
    main()
