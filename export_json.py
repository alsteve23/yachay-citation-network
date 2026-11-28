"""citation_graph.gexf (+ CSV keywords) -> data/graph.js for the D3 dashboard.

Adds per node: Louvain community (undirected, fixed seed) and per community an
automatic label from its most frequent author keywords.

Usage:  python export_json.py <path to Scopus CSV>
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import networkx as nx

HERE = Path(__file__).parent
GEXF = HERE / "citation_graph.gexf"
OUT = HERE / "data" / "graph.js"  # a JS file so index.html opens without a server
TOP_COMMUNITIES = 10  # colored in the dashboard; the rest are grey
GENERIC = {"ecuador", "machine learning", "deep learning", "review", "covid-19", "humans", "human", "article"}


def keywords_by_eid(csv_path):
    csv.field_size_limit(10**9)
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        return {
            r["EID"]: [re.sub(r"<[^>]+>", "", k).strip().lower() for k in r["Author Keywords"].split(";") if k.strip()]
            for r in csv.DictReader(f)
        }


def main(csv_path):
    g = nx.read_gexf(GEXF)
    kw = keywords_by_eid(csv_path)
    comms = nx.community.louvain_communities(g.to_undirected(), seed=42)
    comms.sort(key=len, reverse=True)
    q = nx.community.modularity(g.to_undirected(), comms)
    comm_of = {n: i for i, c in enumerate(comms) for n in c}

    labels = []
    for c in comms[:TOP_COMMUNITIES]:
        counts = Counter(k for n in c for k in kw.get(n, []) if k not in GENERIC)
        top = []
        for k, _ in counts.most_common(6):  # skip singular/plural duplicates
            if all(k.rstrip("s") != t.rstrip("s") for t in top):
                top.append(k)
        labels.append(" · ".join(top[:2]) or "—")

    nodes = [
        {
            "id": n,
            "title": a["title"],
            "year": int(a["year"]),
            "source": a["source"],
            "author": a["first_author"],
            "scopus": int(a["scopus_cited_by"]),
            "c": comm_of[n],
        }
        for n, a in g.nodes(data=True)
    ]
    links = [
        {"source": u, "target": v, "year": int(a["start"]), "self": a["self_citation"] in (True, "true", "True")}
        for u, v, a in g.edges(data=True)
    ]
    out = {"modularity": round(q, 3), "n_communities": len(comms), "community_labels": labels,
           "community_sizes": [len(c) for c in comms[:TOP_COMMUNITIES]], "nodes": nodes, "links": links}
    OUT.write_text("window.GRAPH = " + json.dumps(out, ensure_ascii=False) + ";\n", encoding="utf-8")

    assert len(links) == 1450 and len(nodes) == 900, (len(nodes), len(links))
    print(f"Q={q:.3f}  communities={len(comms)}  self={sum(l['self'] for l in links)}/{len(links)}")
    for i, (lab, c) in enumerate(zip(labels, comms)):
        print(f"  c{i}: {len(c):3d} nodes  {lab}")


if __name__ == "__main__":
    main(sys.argv[1])
