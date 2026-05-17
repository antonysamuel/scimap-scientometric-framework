from pyvis.network import Network
import matplotlib.pyplot as plt
import pandas as pd
import os

def plot_interactive_network(G, output_path, title="Network Graph"):
    """
    Saves an interactive HTML network graph using pyvis.
    """
    # Initialize pyvis network
    net = Network(height="750px", width="100%", bgcolor="#222222", font_color="white", notebook=False)
    
    # Optional: configure physics for better layout, or turn it off if the graph is huge
    net.force_atlas_2based()
    
    # Process nodes to scale their size based on count
    for node, node_attrs in G.nodes(data=True):
        count = node_attrs.get('count', 1)
        # Exponential scaling so high counts are very visibly larger
        size = 15 + (count ** 1.3) * 2
        net.add_node(node, title=f"{node} (Count: {count})", size=size, label=f"{node} ({count})")
        
    # Process edges to scale their width based on weight and ADD explicit labels
    for source, target, edge_attrs in G.edges(data=True):
        weight = edge_attrs.get('weight', 1)
        # Use label=str(weight) to display the weight directly on the line
        net.add_edge(source, target, value=weight, title=f"Co-occurrence: {weight}", label=str(weight))
        
    # Generate the network
    # For pyvis 0.3.2, write_html is the preferred method
    net.write_html(output_path)
    print(f"Interactive network saved to {output_path}")

def plot_publication_trend(df, output_path):
    """
    Plots the number of publications per year.
    """
    if 'year' not in df.columns:
        print("No 'year' column found in data. Skipping trend plot.")
        return
        
    # Clean up year column
    df['year'] = pd.to_numeric(df['year'], errors='coerce')
    counts = df['year'].value_counts().sort_index()
    
    plt.figure(figsize=(10, 6))
    counts.plot(kind='bar', color='skyblue', edgecolor='black')
    plt.title('Publications per Year')
    plt.xlabel('Year')
    plt.ylabel('Number of Publications')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()
    print(f"Publication trend plot saved to {output_path}")

import seaborn as sns

def plot_burst_analysis(burst_data, output_path):
    """
    Plots a heatmap of frequency bursts over time.
    """
    if burst_data is None or burst_data.empty:
        print("No burst data available to plot.")
        return
        
    # Dynamically scale height based on number of items
    num_items = len(burst_data)
    fig_height = max(8, num_items * 0.6)
    plt.figure(figsize=(14, fig_height))
    
    # Fill NaN with 0 for heatmap
    data_to_plot = burst_data.fillna(0)
    
    # Truncate index labels for readability (critical for long citations)
    truncated_index = [str(idx)[:70] + "..." if len(str(idx)) > 70 else str(idx) for idx in data_to_plot.index]
    data_to_plot.index = truncated_index
    
    sns.heatmap(data_to_plot, cmap="YlOrRd", annot=True, fmt=".0f", linewidths=.5)
    
    plt.title('Burst Analysis Over Time')
    plt.xlabel('Year')
    plt.ylabel('Items')
    
    # Use bbox_inches='tight' instead of tight_layout to prevent clipping of long labels
    plt.savefig(output_path, bbox_inches='tight', dpi=150)
    plt.close()
    print(f"Burst analysis heatmap saved to {output_path}")

import networkx as nx

def plot_timezone_network(G, first_years, output_path, title="Timezone Network", top_n=100):
    """
    Plots a CiteSpace-style Timezone network chronologically based on the first year.
    """
    if len(G.nodes()) == 0 or not first_years:
        print("No data available for timezone network.")
        return
        
    # Filter graph to top N nodes by frequency/count to avoid clutter
    nodes_sorted = sorted(G.nodes(data=True), key=lambda x: x[1].get('count', 0), reverse=True)
    top_nodes = [n[0] for n in nodes_sorted[:top_n]]
    sub_g = G.subgraph(top_nodes)
    
    # Extract years for nodes in sub_g
    node_years = {n: first_years.get(n, 0) for n in sub_g.nodes()}
    valid_years = [y for y in node_years.values() if y > 0]
    
    if not valid_years:
        print("No valid year data for top nodes.")
        return
        
    min_year = min(valid_years)
    max_year = max(valid_years)
    
    # Calculate positions
    pos = {}
    year_groups = {}
    for node, year in node_years.items():
        if year <= 0:
            year = min_year # Fallback
        if year not in year_groups:
            year_groups[year] = []
        year_groups[year].append(node)
        
    # Distribute Y coordinates for nodes in the same year
    for year, nodes in year_groups.items():
        # Sort nodes by count within the year so bigger ones are centered or ordered
        nodes = sorted(nodes, key=lambda n: sub_g.nodes[n].get('count', 0), reverse=True)
        n_nodes = len(nodes)
        
        # Spread evenly between 0.1 and 0.9
        if n_nodes == 1:
            y_positions = [0.5]
        else:
            y_positions = [0.1 + (0.8 * i / (n_nodes - 1)) for i in range(n_nodes)]
            
        for i, node in enumerate(nodes):
            pos[node] = (year, y_positions[i])
            
    # Setup Figure
    fig, ax = plt.subplots(figsize=(max(14, (max_year - min_year) * 1.5), 10))
    ax.set_title(title, fontsize=18, fontweight='bold', pad=20)
    
    # Draw background alternating bands
    for i, year in enumerate(range(min_year, max_year + 1)):
        # Alternate colors
        color = '#ffebee' if i % 2 == 0 else '#ffffff'
        ax.axvspan(year - 0.5, year + 0.5, facecolor=color, alpha=0.5, zorder=0)
        
        # Add year text at the bottom
        ax.text(year, 0.02, str(year), ha='center', va='center', fontweight='bold', color='#d32f2f', fontsize=12)
        
    # Set limits
    ax.set_xlim(min_year - 0.5, max_year + 0.5)
    ax.set_ylim(0, 1)
    
    # Hide axes
    ax.axis('off')
    
    # Draw Edges
    edges = sub_g.edges(data=True)
    if edges:
        weights = [min(3, max(0.2, e[2].get('weight', 1) * 0.3)) for e in edges]
        nx.draw_networkx_edges(sub_g, pos, ax=ax, alpha=0.4, edge_color='#0288d1', width=weights)
        
    # Draw Nodes
    counts = [sub_g.nodes[n].get('count', 1) for n in sub_g.nodes()]
    max_count = max(counts) if counts else 1
    # Scale node sizes dynamically
    node_sizes = [(c / max_count) * 3000 + 150 for c in counts]
    
    # Use Diamond shape 'D' and gradient-like colors to mimic CiteSpace
    nx.draw_networkx_nodes(sub_g, pos, ax=ax, node_size=node_sizes, node_color='#ffea00', 
                           edgecolors='#c62828', linewidths=2.5, node_shape='D', alpha=0.9)
                           
    # Draw Labels (Only for top nodes to prevent intense clutter)
    labels = {n: (n[:30] + "..." if len(n) > 30 else n) for n in top_nodes[:min(40, len(top_nodes))]}
    
    # Add a slight vertical offset for text so it doesn't cover the diamond center
    label_pos = {k: (v[0], v[1] + 0.02) for k, v in pos.items()}
    nx.draw_networkx_labels(sub_g, label_pos, labels=labels, ax=ax, font_size=10, font_weight='bold', font_color='#b71c1c')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f"Timezone network saved to {output_path}")

def plot_burst_timeline(burst_list, start_year, end_year, output_path, title="Top-5 Keywords by Burst"):
    """
    Plots a timeline chart similar to CiteSpace burst analysis tables.
    burst_list is a list of dicts: [{'name': 'KW', 'strength': 1.5, 'begin': 2020, 'end': 2022}]
    """
    if not burst_list:
        print("No burst timeline data available.")
        return
        
    # Create figure
    fig, ax = plt.subplots(figsize=(12, max(4, len(burst_list) * 0.8)))
    
    # Hide axes
    ax.axis('off')
    
    # Define column positions
    col_name = 0.05
    col_strength = 0.55
    col_begin = 0.65
    col_end = 0.72
    col_bar = 0.80
    
    # Draw Headers
    y_pos = len(burst_list) + 1
    ax.text(col_name + 0.15, y_pos, "Keywords", fontweight='bold', ha='center', fontsize=12)
    ax.text(col_strength, y_pos, "Burst", fontweight='bold', ha='center', fontsize=12)
    ax.text(col_begin, y_pos, "Begin", fontweight='bold', ha='center', fontsize=12)
    ax.text(col_end, y_pos, "End", fontweight='bold', ha='center', fontsize=12)
    ax.text(col_bar + 0.1, y_pos, f"{start_year} - {end_year}", fontweight='bold', ha='center', fontsize=12)
    
    # Draw Title at the bottom
    ax.text(0.5, -1, title, fontweight='bold', ha='center', fontsize=16)
    
    # Draw each row
    for i, item in enumerate(burst_list):
        y = len(burst_list) - i
        
        # We need to wrap long names
        name = item['name']
        if len(name) > 60:
            name = name[:57] + "..."
            
        ax.text(col_name, y, name, ha='left', va='center', fontsize=10)
        ax.text(col_strength, y, f"{item['strength']:.2f}", ha='center', va='center', fontsize=10)
        ax.text(col_begin, y, str(item['begin']), ha='center', va='center', fontweight='bold', fontsize=10)
        ax.text(col_end, y, str(item['end']), ha='center', va='center', fontsize=10)
        
        # Draw the background timeline line (light blue)
        bar_start_x = col_bar
        bar_end_x = 0.98
        bar_width = bar_end_x - bar_start_x
        
        ax.hlines(y, bar_start_x, bar_end_x, color='lightblue', linewidth=4)
        
        # Calculate burst segment coordinates
        total_years = max(1, end_year - start_year)
        
        # Avoid division by zero and handle bounds
        b_start = max(start_year, item['begin'])
        b_end = min(end_year, item['end'])
        
        x_start = bar_start_x + ((b_start - start_year) / total_years) * bar_width
        x_end = bar_start_x + ((b_end - start_year) / total_years) * bar_width
        
        # If begin == end, give it a minimum width so it's visible
        if x_start == x_end:
            x_end += (bar_width / total_years) * 0.8
            
        ax.hlines(y, x_start, x_end, color='red', linewidth=4)

    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight', dpi=150)
    plt.close()
    print(f"Burst timeline saved to {output_path}")

# ─────────────────────────────────────────────
# Journal Analysis
# ─────────────────────────────────────────────
def plot_journal_analysis(journal_counts, output_path):
    """Bar chart of publication count by journal/source."""
    if journal_counts is None or journal_counts.empty:
        return

    fig, ax = plt.subplots(figsize=(14, 8))
    colors = plt.cm.viridis([i / len(journal_counts) for i in range(len(journal_counts))])
    bars = ax.barh(journal_counts.index[::-1], journal_counts.values[::-1],
                   color=colors, edgecolor='white', linewidth=0.5)

    # Annotate bars with count
    for bar, val in zip(bars, journal_counts.values[::-1]):
        ax.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height() / 2,
                str(val), va='center', fontsize=9, fontweight='bold', color='#333')

    ax.set_title('Top Publication Sources / Journals', fontsize=16, fontweight='bold', pad=15)
    ax.set_xlabel('Number of Publications', fontsize=12)
    ax.set_ylabel('')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight', dpi=150)
    plt.close()
    print(f"Journal analysis plot saved to {output_path}")

# ─────────────────────────────────────────────
# Keyword Trend Lines
# ─────────────────────────────────────────────
def plot_keyword_trends(trend_df, output_path, title='Top Keyword Trends Over Time'):
    """Line chart showing how each top keyword's frequency changes year by year."""
    if trend_df is None or trend_df.empty:
        return

    fig, ax = plt.subplots(figsize=(14, 7))
    cmap = plt.cm.tab10
    for i, kw in enumerate(trend_df.columns):
        ax.plot(trend_df.index, trend_df[kw], marker='o', linewidth=2,
                label=kw, color=cmap(i % 10))

    ax.set_title(title, fontsize=16, fontweight='bold', pad=15)
    ax.set_xlabel('Year', fontsize=12)
    ax.set_ylabel('Frequency', fontsize=12)
    ax.legend(bbox_to_anchor=(1.01, 1), loc='upper left', fontsize=9, framealpha=0.8)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight', dpi=150)
    plt.close()
    print(f"Keyword trend plot saved to {output_path}")

# ─────────────────────────────────────────────
# Word Cloud
# ─────────────────────────────────────────────
def plot_word_cloud(item_lists, output_path, title='Keyword Word Cloud'):
    """Generates a word cloud from a list-of-lists of keywords."""
    try:
        from wordcloud import WordCloud
    except ImportError:
        print("wordcloud not installed, skipping word cloud.")
        return

    freq = {}
    for items in item_lists:
        for item in items:
            item = str(item).strip()
            if item:
                freq[item] = freq.get(item, 0) + 1

    if not freq:
        return

    wc = WordCloud(width=1400, height=700, background_color='white',
                   colormap='viridis', max_words=150,
                   collocations=False).generate_from_frequencies(freq)

    fig, ax = plt.subplots(figsize=(14, 7))
    ax.imshow(wc, interpolation='bilinear')
    ax.axis('off')
    ax.set_title(title, fontsize=18, fontweight='bold', pad=12)
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight', dpi=150)
    plt.close()
    print(f"Word cloud saved to {output_path}")

# ─────────────────────────────────────────────
# LDA Topic Modeling Chart
# ─────────────────────────────────────────────
def plot_topic_modeling(topics, output_path):
    """Bar chart grid visualizing LDA topics and their top words."""
    if not topics:
        return

    n_topics = len(topics)
    n_cols = min(3, n_topics)
    n_rows = (n_topics + n_cols - 1) // n_cols

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(6 * n_cols, 4 * n_rows))
    fig.suptitle('LDA Topic Modeling of Abstracts', fontsize=16, fontweight='bold', y=1.01)

    if n_topics == 1:
        axes = [axes]
    else:
        axes = axes.flatten()

    cmap = plt.cm.Set2
    for i, (topic_id, words) in enumerate(topics):
        ax = axes[i]
        labels = [w[0] for w in words]
        scores = [w[1] for w in words]
        bars = ax.barh(labels[::-1], scores[::-1], color=cmap(i / n_topics))
        ax.set_title(f'Topic {topic_id + 1}', fontsize=13, fontweight='bold')
        ax.set_xlabel('Score')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

    # Hide unused subplots
    for j in range(n_topics, len(axes)):
        axes[j].set_visible(False)

    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight', dpi=150)
    plt.close()
    print(f"Topic modeling chart saved to {output_path}")

# ─────────────────────────────────────────────
# Author Impact Bar Chart
# ─────────────────────────────────────────────
def plot_author_impact(author_impact_df, output_path, top_n=20):
    """Horizontal bar chart of top authors by publication count."""
    if author_impact_df is None or author_impact_df.empty:
        return

    df = author_impact_df.head(top_n).copy()
    fig, ax = plt.subplots(figsize=(14, max(6, len(df) * 0.45)))

    colors = plt.cm.plasma([i / len(df) for i in range(len(df))])
    bars = ax.barh(df['Author'][::-1], df['Publications'][::-1], color=colors, edgecolor='white')

    for bar, val in zip(bars, df['Publications'][::-1]):
        ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height() / 2,
                str(val), va='center', fontsize=9, fontweight='bold')

    ax.set_title('Top Authors by Publication Count', fontsize=16, fontweight='bold', pad=15)
    ax.set_xlabel('Publications in Dataset', fontsize=12)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight', dpi=150)
    plt.close()
    print(f"Author impact chart saved to {output_path}")
