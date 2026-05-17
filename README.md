# scimap

> Bibliometric and scientometric analysis from the command line.

[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![uv](https://img.shields.io/badge/managed%20with-uv-orange)](https://github.com/astral-sh/uv)

If you've used **CiteSpace**, **VOSviewer**, or **Biblioshiny** and wished you could script the whole thing — this is that. Give it a Web of Science `.bib` export and it generates networks, burst timelines, keyword trends, topic models, and citation matrices without clicking through a GUI.

Useful for:
- Systematic literature reviews
- Research trend analysis and keyword burst detection
- Building co-citation and bibliographic coupling networks
- Producing figures for thesis chapters or journal papers

---

## What it does

The framework runs a full analysis pipeline on your `.bib` file. Here's what you actually get out of it:

**Networks (interactive HTML — open in any browser)**
- Co-author collaboration network
- Keyword co-occurrence network
- Country collaboration network
- Institution collaboration network
- Document co-citation network
- Bibliographic coupling network

**Static Charts (PNG)**
- Publication trend by year
- Top journals / publication sources
- Keyword word cloud
- Keyword temporal trends (line plots)
- Keyword burst analysis heatmap (CiteSpace-style)
- Citation burst analysis heatmap
- Keyword burst timeline (tabular, similar to CiteSpace)
- Citation burst timeline
- Chronological timezone network of keywords
- Top authors by publication count
- LDA topic modeling results (5 topics from abstracts)

**Tables and Matrices (CSV)**
- Keyword centrality metrics (frequency, betweenness centrality, degree)
- Country centrality metrics
- Institution centrality metrics
- Author impact table (publications, degree, betweenness)
- Co-author adjacency matrix
- Keyword co-occurrence adjacency matrix
- Country co-occurrence adjacency matrix
- Institution collaboration adjacency matrix

---

## Setup

This project uses `uv` for environment management.

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone the repo and go into the project folder
cd scientometrics_fw

# Run directly — uv handles the environment automatically
uv run main.py path/to/your/file.bib
```

No manual `pip install`, no virtualenv activation. `uv` resolves and installs everything on first run.

---

## Usage

```bash
uv run main.py <input.bib> [options]
```

**Options**

| Flag | Default | Description |
|---|---|---|
| `--output-dir` | `output/` | Where to save all generated files |
| `--keyword-source` | `both` | Where to extract keywords from: `title`, `abstract`, or `both` |
| `--topic` | None | Seed phrase for KeyBERT extraction (e.g., `"agentic AI"`) |
| `--min-node-freq` | `1` | Drop nodes appearing fewer than N times — cleans up cluttered networks |
| `--min-edge-weight` | `1` | Drop edges with fewer than N co-occurrences |

**Examples**

```bash
# Basic run
uv run main.py savedrecs.bib

# Filter out noise — only show nodes/edges that appear at least twice
uv run main.py savedrecs.bib --min-node-freq 2 --min-edge-weight 2

# Guide keyword extraction toward a specific topic
uv run main.py savedrecs.bib --topic "machine learning in biotechnology"
```

---

## Input format

Expects `.bib` files exported from **Web of Science**. The framework reads these fields directly — no external API needed:

- `Author` → co-author networks
- `Affiliation` → country and institution networks
- `Keywords` → keyword networks and burst analysis
- `Cited-References` → co-citation and burst analysis
- `Journal` → journal analysis
- `Abstract` → topic modeling
- `Year` → all temporal analyses

If a field is missing in your file, that analysis is just skipped gracefully.

---

## Output files

Everything lands in `output/` (or whatever you set with `--output-dir`):

```
output/
├── coauthor_network.html
├── keyword_network.html
├── country_network.html
├── institution_network.html
├── cocitation_network.html
├── bibliographic_coupling_network.html
├── publication_trend.png
├── journal_analysis.png
├── keyword_wordcloud.png
├── keyword_trends.png
├── keyword_burst_analysis.png
├── citation_burst_analysis.png
├── keyword_burst_timeline.png
├── citation_burst_timeline.png
├── keyword_timezone_network.png
├── author_impact.png
├── topic_modeling.png
├── keyword_metrics.csv
├── country_metrics.csv
├── institution_metrics.csv
├── author_impact.csv
├── keyword_matrix.csv
├── coauthor_matrix.csv
├── country_matrix.csv
└── institution_matrix.csv
```

The `.html` files are self-contained — you can share them directly without any server.

---

## How the key analyses work

**Burst detection** — identifies keywords and references that spike suddenly in a given period. Uses variance-scaled frequency to find items whose citation count significantly exceeds their mean in a specific window. Output looks like CiteSpace's red bar timeline.

**Co-citation network** — two references are linked when they appear together in the same paper's reference list. Nodes that cluster together tend to represent a shared intellectual foundation in the field.

**Bibliographic coupling** — two papers in your dataset are linked when they cite the same third paper. Unlike co-citation, this doesn't depend on who cites your papers — it measures similarity based on what your papers themselves reference.

**Timezone network** — keywords are placed on a horizontal timeline based on their first year of appearance, so you can see when topics entered the conversation and how they connect to later work.

**Topic modeling** — runs LDA on the abstract field. Topics are not labeled automatically — you'll want to read the top words per topic and assign a name based on your domain knowledge.

---

## Project structure

```
scientometrics_fw/
├── main.py                    # Entry point — orchestrates everything
└── scientometrics/
    ├── parser.py              # Parses .bib files, extracts authors/keywords/countries/institutions
    ├── analysis.py            # All network building and metric calculation
    └── visualize.py           # All plotting functions (pyvis, matplotlib, seaborn, wordcloud)
```

---

## Dependencies

Managed automatically by `uv`:

- `bibtexparser` — parses `.bib` files
- `pandas`, `networkx` — data manipulation and graph construction
- `pyvis` — interactive network HTML generation
- `matplotlib`, `seaborn` — static charts
- `wordcloud` — word cloud generation
- `scikit-learn` — LDA topic modeling

---

## Notes

- Built around Web of Science exports. Other `.bib` formats (Scopus, Zotero) may work but field names differ — check `parser.py` if a field isn't being picked up.
- Large files (1000+ records) will make bibliographic coupling slow — it's O(n²) by nature. Everything else scales fine.
- The `--min-node-freq` and `--min-edge-weight` flags matter a lot for readability. On any dataset over 50 papers, start with `2` for both.
- Topic labels from LDA aren't assigned automatically — read the top words per topic and name them based on your domain knowledge.

---

## vs CiteSpace / VOSviewer

| | scimap | CiteSpace | VOSviewer |
|---|---|---|---|
| Scripted / automatable | ✅ | ❌ | ❌ |
| Works on any OS | ✅ | ✅ (Java) | ✅ (Java) |
| Burst detection | ✅ | ✅ | ❌ |
| Co-citation network | ✅ | ✅ | ✅ |
| Bibliographic coupling | ✅ | ❌ | ✅ |
| Topic modeling (LDA) | ✅ | ❌ | ❌ |
| Raw matrix export | ✅ | ❌ | ❌ |
| Free & open source | ✅ | ✅ | ✅ |

The GUI tools are great for exploration but painful when you need reproducible figures or want to swap in a new `.bib` file without repeating everything by hand.

---

## Contributing

This started as a research tool for a single project, so there's a lot of room to improve it. If you run into issues with your `.bib` file format, open an issue with a sample (anonymised if needed) and I'll take a look.

Pull requests welcome — especially for:
- Scopus / Zotero format support
- Better country/institution name normalization
- BERTopic as an alternative to LDA
- Exporting figures to publication-ready formats

---

## GitHub Topics

If you fork or reference this, useful topics to tag: `scientometrics` `bibliometrics` `science-mapping` `citation-analysis` `co-citation` `keyword-burst` `literature-review` `research-tools` `networkx` `citespace-alternative`

---

## License

MIT
