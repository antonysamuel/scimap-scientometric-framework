import argparse
import os
import pandas as pd
from scientometrics.parser import parse_bib_file, process_dataframe
from scientometrics.analysis import build_coauthor_network, build_keyword_network, calculate_keyword_bursts
from scientometrics.visualize import plot_interactive_network, plot_publication_trend, plot_burst_analysis

def main():
    parser = argparse.ArgumentParser(description="Scientometric Analysis Framework")
    parser.add_argument("input_file", help="Path to the .bib file")
    parser.add_argument("--output-dir", default="output", help="Directory to save outputs")
    parser.add_argument("--keyword-source", choices=['title', 'abstract', 'both'], default='both', 
                        help="Source of text for keyword extraction (default: both)")
    parser.add_argument("--topic", type=str, default=None, 
                        help="Optional seed topic to guide KeyBERT keyword extraction")
    parser.add_argument("--min-node-freq", type=int, default=1,
                        help="Minimum frequency threshold to include a node in networks")
    parser.add_argument("--min-edge-weight", type=int, default=1,
                        help="Minimum weight threshold to include an edge in networks")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.output_dir):
        os.makedirs(args.output_dir)
        
    print(f"Loading and parsing {args.input_file}...")
    try:
        df = parse_bib_file(args.input_file)
        print(f"Loaded {len(df)} records.")
    except Exception as e:
        print(f"Error parsing file: {e}")
        return
        
    print("Processing data (extracting authors, keywords, countries)...")
    df = process_dataframe(df, keyword_source=args.keyword_source, topic=args.topic)
    
    from scientometrics.analysis import build_country_network, calculate_network_metrics, filter_network, export_adjacency_matrix
    
    print("Building networks...")
    coauthor_net = build_coauthor_network(df)
    keyword_net = build_keyword_network(df)
    country_net = build_country_network(df)
    
    if args.min_node_freq > 1 or args.min_edge_weight > 1:
        print(f"Applying filters (min_node_freq={args.min_node_freq}, min_edge_weight={args.min_edge_weight})...")
        coauthor_net = filter_network(coauthor_net, args.min_node_freq, args.min_edge_weight)
        keyword_net = filter_network(keyword_net, args.min_node_freq, args.min_edge_weight)
        country_net = filter_network(country_net, args.min_node_freq, args.min_edge_weight)
    
    print(f"Co-author network: {coauthor_net.number_of_nodes()} nodes, {coauthor_net.number_of_edges()} edges.")
    print(f"Keyword network: {keyword_net.number_of_nodes()} nodes, {keyword_net.number_of_edges()} edges.")
    print(f"Country network: {country_net.number_of_nodes()} nodes, {country_net.number_of_edges()} edges.")
    
    print("Exporting Adjacency Matrices...")
    export_adjacency_matrix(coauthor_net, os.path.join(args.output_dir, "coauthor_matrix.csv"))
    export_adjacency_matrix(keyword_net, os.path.join(args.output_dir, "keyword_matrix.csv"))
    export_adjacency_matrix(country_net, os.path.join(args.output_dir, "country_matrix.csv"))
    
    print("Calculating network centrality metrics...")
    keyword_metrics_df = calculate_network_metrics(keyword_net, top_n=20)
    country_metrics_df = calculate_network_metrics(country_net, top_n=20)
    
    if not keyword_metrics_df.empty:
        keyword_metrics_df.to_csv(os.path.join(args.output_dir, "keyword_metrics.csv"), index=False)
    if not country_metrics_df.empty:
        country_metrics_df.to_csv(os.path.join(args.output_dir, "country_metrics.csv"), index=False)
    
    print("Calculating keyword bursts...")
    keyword_burst_data = calculate_keyword_bursts(df, target_col='keyword_list')
    
    print("Calculating citation bursts...")
    citation_burst_data = calculate_keyword_bursts(df, target_col='cited_references_list')
    
    from scientometrics.analysis import calculate_burst_timelines
    from scientometrics.visualize import plot_burst_timeline
    
    print("Calculating burst timelines...")
    keyword_timeline = calculate_burst_timelines(df, top_n=5, target_col='keyword_list')
    citation_timeline = calculate_burst_timelines(df, top_n=5, target_col='cited_references_list')
    
    print("Generating visualizations...")
    plot_interactive_network(
        coauthor_net, 
        os.path.join(args.output_dir, "coauthor_network.html"),
        title="Co-author Network"
    )
    
    plot_interactive_network(
        country_net, 
        os.path.join(args.output_dir, "country_network.html"),
        title="Country Collaboration Network"
    )
    
    plot_interactive_network(
        keyword_net, 
        os.path.join(args.output_dir, "keyword_network.html"),
        title="Keyword Co-occurrence Network"
    )
    
    plot_publication_trend(
        df, 
        os.path.join(args.output_dir, "publication_trend.png")
    )
    
    if keyword_burst_data is not None and not keyword_burst_data.empty:
        plot_burst_analysis(
            keyword_burst_data,
            os.path.join(args.output_dir, "keyword_burst_analysis.png")
        )
        
    if citation_burst_data is not None and not citation_burst_data.empty:
        plot_burst_analysis(
            citation_burst_data,
            os.path.join(args.output_dir, "citation_burst_analysis.png")
        )
        
    valid_years = pd.to_numeric(df['year'], errors='coerce').dropna()
    if not valid_years.empty:
        start_year = int(valid_years.min())
        end_year = int(valid_years.max())
        
        if keyword_timeline:
            plot_burst_timeline(
                keyword_timeline,
                start_year,
                end_year,
                os.path.join(args.output_dir, "keyword_burst_timeline.png"),
                title="Top-5 Keywords by Burst"
            )
            
        if citation_timeline:
            plot_burst_timeline(
                citation_timeline,
                start_year,
                end_year,
                os.path.join(args.output_dir, "citation_burst_timeline.png"),
                title="Top-5 References by Burst"
            )
            
    print("Generating timezone network...")
    from scientometrics.analysis import get_node_first_years
    from scientometrics.visualize import plot_timezone_network

    first_years_kw = get_node_first_years(df, target_col='keyword_list')
    if first_years_kw and len(keyword_net.nodes()) > 0:
        plot_timezone_network(
            keyword_net,
            first_years_kw,
            os.path.join(args.output_dir, "keyword_timezone_network.png"),
            title="Timezone Network of Keywords"
        )

    # ── New Analyses ────────────────────────────────────────────────────────
    from scientometrics.analysis import (
        get_journal_counts, build_institution_network,
        get_keyword_trends, build_cocitation_network,
        build_bibliographic_coupling_network,
        get_author_impact, run_topic_modeling
    )
    from scientometrics.visualize import (
        plot_journal_analysis, plot_keyword_trends, plot_word_cloud,
        plot_topic_modeling, plot_author_impact
    )

    # 1. Journal Analysis
    print("Analysing journals...")
    journal_counts = get_journal_counts(df, top_n=20)
    plot_journal_analysis(journal_counts, os.path.join(args.output_dir, "journal_analysis.png"))

    # 2. Institution Collaboration Network
    print("Building institution network...")
    institution_net = build_institution_network(df)
    if args.min_node_freq > 1 or args.min_edge_weight > 1:
        institution_net = filter_network(institution_net, args.min_node_freq, args.min_edge_weight)
    print(f"Institution network: {institution_net.number_of_nodes()} nodes, {institution_net.number_of_edges()} edges.")
    if institution_net.number_of_nodes() > 0:
        plot_interactive_network(
            institution_net,
            os.path.join(args.output_dir, "institution_network.html"),
            title="Institution Collaboration Network"
        )
        export_adjacency_matrix(institution_net, os.path.join(args.output_dir, "institution_matrix.csv"))
        inst_metrics_df = calculate_network_metrics(institution_net, top_n=20)
        if not inst_metrics_df.empty:
            inst_metrics_df.to_csv(os.path.join(args.output_dir, "institution_metrics.csv"), index=False)

    # 3. Keyword Trend Lines
    print("Computing keyword trends...")
    kw_trends = get_keyword_trends(df, top_n=10, target_col='keyword_list')
    if not kw_trends.empty:
        plot_keyword_trends(kw_trends, os.path.join(args.output_dir, "keyword_trends.png"))

    # 4. Word Clouds
    print("Generating word clouds...")
    if 'keyword_list' in df.columns:
        plot_word_cloud(df['keyword_list'].dropna().tolist(),
                        os.path.join(args.output_dir, "keyword_wordcloud.png"),
                        title="Keyword Word Cloud")

    # 5. Document Co-citation Network
    print("Building co-citation network...")
    cocitation_net = build_cocitation_network(df, min_cocitation=2)
    print(f"Co-citation network: {cocitation_net.number_of_nodes()} nodes, {cocitation_net.number_of_edges()} edges.")
    if cocitation_net.number_of_nodes() > 0:
        plot_interactive_network(
            cocitation_net,
            os.path.join(args.output_dir, "cocitation_network.html"),
            title="Document Co-citation Network"
        )

    # 6. Bibliographic Coupling Network
    print("Building bibliographic coupling network...")
    bib_coupling_net = build_bibliographic_coupling_network(df, min_coupling=2)
    print(f"Bibliographic coupling: {bib_coupling_net.number_of_nodes()} nodes, {bib_coupling_net.number_of_edges()} edges.")
    if bib_coupling_net.number_of_nodes() > 0:
        plot_interactive_network(
            bib_coupling_net,
            os.path.join(args.output_dir, "bibliographic_coupling_network.html"),
            title="Bibliographic Coupling Network"
        )

    # 7. Author Impact
    print("Computing author impact metrics...")
    # Use original unfiltered coauthor network for impact (so all authors are present)
    full_coauthor_net = build_coauthor_network(df)
    author_impact_df = get_author_impact(df, full_coauthor_net, top_n=20)
    if not author_impact_df.empty:
        author_impact_df.to_csv(os.path.join(args.output_dir, "author_impact.csv"), index=False)
        plot_author_impact(author_impact_df, os.path.join(args.output_dir, "author_impact.png"))

    # 8. LDA Topic Modeling
    print("Running LDA topic modeling...")
    topics = run_topic_modeling(df, n_topics=5, n_words=10)
    if topics:
        plot_topic_modeling(topics, os.path.join(args.output_dir, "topic_modeling.png"))

    print(f"\nAnalysis complete. All results saved in '{args.output_dir}/'")

if __name__ == "__main__":
    main()
