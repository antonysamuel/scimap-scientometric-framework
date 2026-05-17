import networkx as nx
from itertools import combinations

def build_cooccurrence_network(item_lists):
    """
    Builds a co-occurrence network from a list of lists.
    Items can be authors or keywords.
    """
    G = nx.Graph()
    
    for items in item_lists:
        # Add nodes
        for item in items:
            if G.has_node(item):
                G.nodes[item]['count'] = G.nodes[item].get('count', 0) + 1
            else:
                G.add_node(item, count=1)
                
        # Add edges for all combinations
        for item1, item2 in combinations(items, 2):
            if item1 == item2:
                continue
            
            # Keep order to avoid duplicate edges in undirected graph
            if item1 > item2:
                item1, item2 = item2, item1
                
            if G.has_edge(item1, item2):
                G[item1][item2]['weight'] += 1
            else:
                G.add_edge(item1, item2, weight=1)
                
    return G

def build_coauthor_network(df):
    """
    Builds a co-author network from the dataframe.
    """
    return build_cooccurrence_network(df['author_list'])

def build_keyword_network(df):
    """
    Builds a keyword co-occurrence network from the dataframe.
    """
    return build_cooccurrence_network(df['keyword_list'])

def build_country_network(df):
    """
    Builds a country collaboration network from the dataframe.
    """
    if 'country_list' in df.columns:
        return build_cooccurrence_network(df['country_list'])
    return nx.Graph()

import pandas as pd

def calculate_network_metrics(G, top_n=20):
    """
    Calculates Frequency, Betweenness Centrality, and Degree for nodes in a graph.
    Returns a sorted DataFrame.
    """
    if len(G.nodes()) == 0:
        return pd.DataFrame()
        
    # Calculate degree
    degrees = dict(G.degree())
    
    # Calculate betweenness centrality
    betweenness = nx.betweenness_centrality(G, weight='weight')
    
    # Get frequencies
    frequencies = {node: data.get('count', 0) for node, data in G.nodes(data=True)}
    
    # Combine into a list of dicts
    metrics_list = []
    for node in G.nodes():
        metrics_list.append({
            'Node': node,
            'Frequency': frequencies.get(node, 0),
            'Betweenness Centrality': round(betweenness.get(node, 0.0), 2),
            'Degree': degrees.get(node, 0)
        })
        
    df_metrics = pd.DataFrame(metrics_list)
    # Sort by Frequency (or a combination)
    df_metrics = df_metrics.sort_values(by=['Frequency', 'Betweenness Centrality'], ascending=False).head(top_n)
    
    return df_metrics

import pandas as pd

def calculate_keyword_bursts(df, top_n=15, target_col='keyword_list'):
    """
    Calculates bursts over time and returns a dataframe suitable for heatmap plotting.
    """
    if 'year' not in df.columns or target_col not in df.columns:
        return None
        
    df_clean = df.dropna(subset=['year']).copy()
    df_clean['year'] = pd.to_numeric(df_clean['year'], errors='coerce')
    df_clean = df_clean.dropna(subset=['year'])
    
    # Explode items
    exploded = df_clean[['year', target_col]].explode(target_col)
    exploded = exploded.dropna(subset=[target_col])
    
    if exploded.empty:
        return None
        
    # Pivot to get year-by-item frequencies
    yearly_counts = pd.crosstab(exploded['year'], exploded[target_col])
    
    # Calculate burst score: variance scaled by maximum occurrence
    burst_scores = yearly_counts.std() * yearly_counts.max()
    
    # Get top N bursting items
    top_bursting = burst_scores.nlargest(top_n).index
    
    # Filter the yearly counts to just these items
    burst_data = yearly_counts[top_bursting]
    
    # Transpose so items are rows and years are columns
    return burst_data.T

def calculate_burst_timelines(df, top_n=5, target_col='keyword_list'):
    """
    Calculates burst timelines (strength, begin year, end year) for top items.
    """
    if 'year' not in df.columns or target_col not in df.columns:
        return []
        
    df_clean = df.dropna(subset=['year']).copy()
    df_clean['year'] = pd.to_numeric(df_clean['year'], errors='coerce')
    df_clean = df_clean.dropna(subset=['year'])
    exploded = df_clean[['year', target_col]].explode(target_col).dropna()
    
    if exploded.empty:
        return []
        
    yearly_counts = pd.crosstab(exploded['year'], exploded[target_col])
    
    # Calculate burst score
    burst_scores = yearly_counts.std() * yearly_counts.max()
    top_bursting = burst_scores.nlargest(top_n).index
    
    results = []
    for kw in top_bursting:
        counts = yearly_counts[kw]
        
        avg = counts.mean()
        max_val = counts.max()
        strength = round((max_val / avg) if avg > 0 else 0, 2)
        
        # Define burst as years where the count is >= average
        active_years = counts[counts >= avg].index.tolist()
        if not active_years:
            continue
            
        # Grow window around the peak year
        peak_year = counts.idxmax()
        begin = peak_year
        end = peak_year
        
        while begin - 1 in active_years and counts[begin - 1] >= avg:
            begin -= 1
        while end + 1 in active_years and counts[end + 1] >= avg:
            end += 1
            
        # Limit item name length if it's a citation
        item_name = str(kw)
        if len(item_name) > 80:
            item_name = item_name[:77] + "..."
            
        results.append({
            'name': item_name, 
            'strength': strength,
            'begin': int(begin),
            'end': int(end)
        })
        
    return results

def get_node_first_years(df, target_col='keyword_list'):
    """
    Returns a dictionary mapping each node (item in target_col) to its first year of appearance.
    """
    if 'year' not in df.columns or target_col not in df.columns:
        return {}
        
    df_clean = df.dropna(subset=['year']).copy()
    df_clean['year'] = pd.to_numeric(df_clean['year'], errors='coerce')
    df_clean = df_clean.dropna(subset=['year'])
    
    exploded = df_clean[['year', target_col]].explode(target_col).dropna()
    
    if exploded.empty:
        return {}
        
    # Group by item and get the minimum year
    first_years = exploded.groupby(target_col)['year'].min().to_dict()
    
    return {k: int(v) for k, v in first_years.items()}

def filter_network(G, min_node_freq=1, min_edge_weight=1):
    """
    Filters a network graph to only include nodes and edges above the given thresholds.
    """
    G_filtered = G.copy()
    
    # Remove edges below threshold
    if min_edge_weight > 1:
        edges_to_remove = [(u, v) for u, v, d in G_filtered.edges(data=True) if d.get('weight', 1) < min_edge_weight]
        G_filtered.remove_edges_from(edges_to_remove)
    
    # Remove nodes below threshold
    if min_node_freq > 1:
        nodes_to_remove = [n for n, d in G_filtered.nodes(data=True) if d.get('count', 1) < min_node_freq]
        G_filtered.remove_nodes_from(nodes_to_remove)
    
    # Remove isolated nodes that may have been left after edge removal
    isolates = list(nx.isolates(G_filtered))
    G_filtered.remove_nodes_from(isolates)
    
    return G_filtered

def export_adjacency_matrix(G, output_path):
    """
    Exports the network graph as a raw adjacency matrix CSV file.
    """
    if len(G.nodes()) == 0:
        return
        
    df_matrix = nx.to_pandas_adjacency(G, weight='weight')
    # Save with index to keep row headers
    df_matrix.to_csv(output_path, index=True)

# ─────────────────────────────────────────────
# Journal / Source Analysis
# ─────────────────────────────────────────────
def get_journal_counts(df, top_n=20):
    """Returns a series of the most frequent journals."""
    col = None
    for c in ['journal', 'journal-iso', 'source']:
        if c in df.columns:
            col = c
            break
    if col is None:
        return pd.Series(dtype=int)
    return df[col].dropna().value_counts().head(top_n)

# ─────────────────────────────────────────────
# Institution Collaboration Network
# ─────────────────────────────────────────────
def build_institution_network(df):
    """Builds an institution collaboration network from the dataframe."""
    if 'institution_list' in df.columns:
        return build_cooccurrence_network(df['institution_list'])
    return nx.Graph()

# ─────────────────────────────────────────────
# Keyword Temporal Trends
# ─────────────────────────────────────────────
def get_keyword_trends(df, top_n=10, target_col='keyword_list'):
    """
    Returns a DataFrame of year vs. top keyword frequency — for trend line plots.
    """
    if 'year' not in df.columns or target_col not in df.columns:
        return pd.DataFrame()

    df_c = df.dropna(subset=['year']).copy()
    df_c['year'] = pd.to_numeric(df_c['year'], errors='coerce')
    df_c = df_c.dropna(subset=['year'])

    exploded = df_c[['year', target_col]].explode(target_col).dropna()
    if exploded.empty:
        return pd.DataFrame()

    # Get top keywords overall
    top_kws = exploded[target_col].value_counts().head(top_n).index.tolist()
    filtered = exploded[exploded[target_col].isin(top_kws)]

    pivot = filtered.groupby(['year', target_col]).size().unstack(fill_value=0)
    pivot.index = pivot.index.astype(int)
    pivot = pivot.sort_index()
    return pivot

# ─────────────────────────────────────────────
# Document Co-citation Network
# ─────────────────────────────────────────────
def build_cocitation_network(df, min_cocitation=2):
    """
    Builds a co-citation network from the cited_references_list column.
    Two cited references are linked if they are cited together in the same paper.
    """
    if 'cited_references_list' not in df.columns:
        return nx.Graph()

    G = nx.Graph()
    for refs in df['cited_references_list'].dropna():
        # Extract first author + year as a short ID for readability
        short_refs = []
        for r in refs:
            r = str(r).strip()
            if r:
                # Take only the first 60 chars as label
                short_refs.append(r[:60])

        # Count occurrences of each ref
        for ref in short_refs:
            if G.has_node(ref):
                G.nodes[ref]['count'] = G.nodes[ref].get('count', 0) + 1
            else:
                G.add_node(ref, count=1)

        # Build co-citation edges
        for r1, r2 in combinations(short_refs, 2):
            if r1 == r2:
                continue
            if r1 > r2:
                r1, r2 = r2, r1
            if G.has_edge(r1, r2):
                G[r1][r2]['weight'] += 1
            else:
                G.add_edge(r1, r2, weight=1)

    # Filter by minimum co-citation threshold
    weak_edges = [(u, v) for u, v, d in G.edges(data=True) if d.get('weight', 0) < min_cocitation]
    G.remove_edges_from(weak_edges)
    G.remove_nodes_from(list(nx.isolates(G)))
    return G

# ─────────────────────────────────────────────
# Bibliographic Coupling Network
# ─────────────────────────────────────────────
def build_bibliographic_coupling_network(df, min_coupling=2):
    """
    Two papers are coupled if they share the same reference.
    Returns a network where nodes are paper titles and edges are coupling strength.
    """
    if 'cited_references_list' not in df.columns:
        return nx.Graph()

    title_col = 'title' if 'title' in df.columns else None
    if title_col is None:
        return nx.Graph()

    df_c = df.dropna(subset=[title_col, 'cited_references_list']).copy()

    G = nx.Graph()
    papers = df_c[title_col].tolist()
    refs_lists = df_c['cited_references_list'].tolist()

    # Add nodes
    for paper in papers:
        label = str(paper)[:60]
        G.add_node(label, count=1)

    # For each pair of papers, count shared references
    for i in range(len(papers)):
        for j in range(i + 1, len(papers)):
            shared = set(refs_lists[i]) & set(refs_lists[j])
            if len(shared) >= min_coupling:
                label_i = str(papers[i])[:60]
                label_j = str(papers[j])[:60]
                G.add_edge(label_i, label_j, weight=len(shared))

    G.remove_nodes_from(list(nx.isolates(G)))
    return G

# ─────────────────────────────────────────────
# Author Impact Metrics
# ─────────────────────────────────────────────
def get_author_impact(df, coauthor_G, top_n=20):
    """
    Returns author impact metrics: publication count, degree, and betweenness centrality.
    """
    if 'author_list' not in df.columns:
        return pd.DataFrame()

    pub_counts = {}
    for author_list in df['author_list'].dropna():
        for author in author_list:
            pub_counts[author] = pub_counts.get(author, 0) + 1

    if len(coauthor_G.nodes()) == 0:
        return pd.DataFrame()

    degrees = dict(coauthor_G.degree())
    betweenness = nx.betweenness_centrality(coauthor_G, weight='weight')

    rows = []
    for author in coauthor_G.nodes():
        rows.append({
            'Author': author,
            'Publications': pub_counts.get(author, 0),
            'Degree': degrees.get(author, 0),
            'Betweenness Centrality': round(betweenness.get(author, 0.0), 3)
        })

    df_impact = pd.DataFrame(rows)
    df_impact = df_impact.sort_values(by=['Publications', 'Degree'], ascending=False).head(top_n)
    return df_impact

# ─────────────────────────────────────────────
# Abstract Topic Modeling (LDA)
# ─────────────────────────────────────────────
def run_topic_modeling(df, n_topics=5, n_words=10):
    """
    Runs LDA topic modeling on abstracts. Returns list of (topic_id, [(word, score)]).
    """
    if 'abstract' not in df.columns:
        return []

    abstracts = df['abstract'].dropna().tolist()
    if len(abstracts) < n_topics:
        return []

    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.decomposition import LatentDirichletAllocation

    vectorizer = CountVectorizer(max_df=0.9, min_df=2, stop_words='english', max_features=500)
    try:
        X = vectorizer.fit_transform(abstracts)
    except ValueError:
        return []

    lda = LatentDirichletAllocation(n_components=n_topics, random_state=42, max_iter=20)
    lda.fit(X)

    feature_names = vectorizer.get_feature_names_out()
    topics = []
    for idx, topic in enumerate(lda.components_):
        top_words = [(feature_names[i], round(topic[i], 3))
                     for i in topic.argsort()[:-n_words - 1:-1]]
        topics.append((idx, top_words))
    return topics

