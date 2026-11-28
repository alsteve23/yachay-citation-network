# Citation islands: Yachay Tech

Interactive dashboard of the citation network between Yachay Tech documents (Scopus export, 2014–2027).
Data Visualization course, Quiz 3 (graph type 9: citations between documents).

**Live dashboard:** https://alsteve23.github.io/yachay-citation-network/

**Question:** between 2014 and 2027, did Yachay Tech build a shared knowledge base across research groups, or did each group grow by citing its own previous work?

## Run
Open `index.html` in a browser (no server needed). Default theme is dark; Light and Yachay are available with the buttons or `?theme=light`. URL parameters open a given view:
`index.html?year=2021`, `?mode=year&year=2024`, `?hide=1`.

## Pipeline
1. `python build_citation_graph.py`: reads the Scopus CSV (not in the repo) and writes `citation_graph.gexf`.
   A document is cited when its normalized title appears inside another document's reference list.
   An edge is a **self-citation** when the citing and cited papers share at least one Scopus author ID.
2. `python export_json.py <scopus.csv>`: computes Louvain communities (seed 42), labels them by their most frequent author keywords and writes `data/graph.js`.

## Dashboard
- Force layout computed once over the whole network, so papers keep their position across years.
- Year slider with play, cumulative or annual mode, and a "hide self-citations" filter.
- Grey edges = self-citations; red edges = non-shared-author citations (no author in common).
- Side panel: KPIs, cumulative citations, share of non-shared-author citations (cumulative line, per-year dots; no dot for the incomplete 2027), most cited papers and community legend (click to focus).
