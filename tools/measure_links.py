"""The slower chance tests: bridges, mirrors, and Hebrew-to-Greek links. Usage: python3 tools/measure_links.py > book/measured_links.json"""
import json
import bridge, linkpages, tables

def sources(cut=45):
    """New Testament book -> links at or above the cut, share of its verses reached, and the Old Testament books they come from."""
    import collections
    size = collections.Counter(r.split(".")[0] for r in linkpages.greek_sides()[1])
    hit, by, n = collections.defaultdict(set), collections.defaultdict(collections.Counter), collections.Counter()
    for s, a, b, _ in linkpages.across():
        if s >= cut:
            k = b.split(".")[0]
            hit[k].add(b); by[k][a.split(".")[0]] += 1; n[k] += 1
    return {k: dict(links=n[k], verses_reached=round(100 * len(hit[k]) / size[k], 1), top=by[k].most_common(6)) for k in sorted(n, key=lambda k: -len(hit[k]) / size[k])}


if __name__ == "__main__":
    pairs, lucky = bridge.luck()
    m, p = tables.mirror_counts()
    fake = [tables.mirror_counts(k) for k in range(20)]
    print(json.dumps(dict(
        bridge=dict(random_pairs=pairs, bridged_by_luck=lucky, floor_bits=bridge.FLOOR),
        deep_mirrors=dict(real=m, shuffled=round(sum(a for a, _ in fake) / 20)), same_order=dict(real=p, shuffled=round(sum(b for _, b in fake) / 20)),
        sources=sources(),
        across={str(c): dict(real=r, shuffled=round(f, 1)) for c, (r, f) in linkpages.baseline().items()}), indent=1))
