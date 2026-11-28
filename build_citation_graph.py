"""Temporal citation network between Yachay Tech documents (Scopus export).

Node = document. Edge = citing -> cited, both inside the dataset.
Matching: only ~4% of references carry a DOI, so a document is considered cited
when its normalized title (lowercase, [a-z0-9] only) appears inside a normalized
reference of another document.

Time: cumulative. A node appears in its publication year; an edge appears in the
citing year and never disappears (a citation is permanent).

Usage:  python build_citation_graph.py
Output: citation_graph.gexf (open in Gephi; Timeline uses the 'start' attribute)
"""
import csv
import re
from collections import Counter
from pathlib import Path

import networkx as nx

HERE = Path(__file__).parent
CSV_PATH = HERE / "yachay_af_id_ 60105012.csv"
OUT_PATH = HERE / "citation_graph.gexf"
MIN_TITLE_LEN = 25  # shorter normalized titles ("introduction", ...) give false matches
EXCLUDED_TYPES = {"Erratum"}  # an erratum repeats the title of the paper it corrects


def norm(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def period(year):
    if year <= 2017:
        return "2014-2017"
    if year <= 2021:
        return "2018-2021"
    return "2022-2027"


def load_docs():
    csv.field_size_limit(10**9)
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["Document Type"] not in EXCLUDED_TYPES]
    for r in rows:
        r["year"] = int(r["Year"])
        r["authors"] = {a.strip() for a in r["Author(s) ID"].split(";") if a.strip()}
        # '|' separates references so a title can never match across two of them
        r["refs_norm"] = "|".join(norm(ref) for ref in r["References"].split("; "))
    return rows


def find_citations(docs):
    titles = {}
    for i, d in enumerate(docs):
        t = norm(d["Title"])
        if len(t) >= MIN_TITLE_LEN:
            titles[t] = i  # duplicated titles keep the last one
    edges = set()
    for i, d in enumerate(docs):
        for t, j in titles.items():
            if j != i and t in d["refs_norm"]:
                edges.add((i, j))
    return edges


def build_graph(docs, edges):
    g = nx.DiGraph(mode="dynamic")
    used = {x for e in edges for x in e}  # isolated documents add no information
    for i in used:
        d = docs[i]
        g.add_node(
            d["EID"],
            label=d["Title"][:60],
            title=d["Title"],
            year=d["year"],
            period=period(d["year"]),
            source=d["Source title"],
            doc_type=d["Document Type"],
            first_author=d["Authors"].split(";")[0].strip(),
            scopus_cited_by=int(d["Cited by"] or 0),
            start=d["year"],
        )
    for i, j in edges:
        citing, cited = docs[i], docs[j]
        g.add_edge(
            citing["EID"],
            cited["EID"],
            # online-first papers can "cite the future"; the edge cannot exist before both nodes
            start=max(citing["year"], cited["year"]),
            self_citation=bool(citing["authors"] & cited["authors"]),
        )
    return g


def report(docs, edges, g):
    backward = sum(docs[i]["year"] >= docs[j]["year"] for i, j in edges)
    self_cites = sum(1 for *_, a in g.edges(data=True) if a["self_citation"])
    print(f"documents: {len(docs)}  |  nodes in graph: {g.number_of_nodes()}  |  edges: {g.number_of_edges()}")
    print(f"edges pointing back in time: {backward / len(edges):.1%}  (sanity check of the matching)")
    print(f"self-citations (citing and cited share an author ID): {self_cites / len(edges):.1%}")
    print("edges by citing year:", dict(sorted(Counter(docs[i]["year"] for i, _ in edges).items())))
    print("\ntop 10 most cited inside Yachay (internal in-degree):")
    for eid, k in sorted(g.in_degree, key=lambda x: -x[1])[:10]:
        n = g.nodes[eid]
        print(f"  {k:3d}  {n['year']}  {n['title'][:80]}")


def main():
    docs = load_docs()
    edges = find_citations(docs)
    g = build_graph(docs, edges)
    assert all(u != v for u, v in g.edges), "self-loop"
    assert g.number_of_edges() == len(edges)
    nx.write_gexf(g, OUT_PATH)
    report(docs, edges, g)
    print(f"\nwritten: {OUT_PATH.name}")


if __name__ == "__main__":
    main()
