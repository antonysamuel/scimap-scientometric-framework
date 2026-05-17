import bibtexparser
import pandas as pd
import re

# Lazily load KeyBERT to save startup time
kw_model = None

def get_kw_model():
    global kw_model
    if kw_model is None:
        print("Loading KeyBERT model (this may take a moment)...")
        from keybert import KeyBERT
        kw_model = KeyBERT()
    return kw_model

def parse_bib_file(file_path):
    """
    Parses a bibtex file and returns a pandas DataFrame.
    """
    with open(file_path, 'r', encoding='utf-8') as bibtex_file:
        bib_database = bibtexparser.load(bibtex_file)
    
    entries = bib_database.entries
    df = pd.DataFrame(entries)
    
    return df

def extract_authors(author_field):
    """
    Extracts a list of authors from a bibtex author string.
    """
    if pd.isna(author_field) or not author_field:
        return []
    
    authors = [a.strip() for a in author_field.replace('\n', ' ').split(' and ')]
    return authors

def extract_keywords_with_keybert(texts, topic=None):
    """
    Uses KeyBERT to extract the top meaningful keywords from a list of texts.
    """
    if not texts:
        return []
        
    model = get_kw_model()
    seed_keywords = [topic] if topic else None
    
    # Process texts using KeyBERT
    extracted = model.extract_keywords(
        texts, 
        keyphrase_ngram_range=(1, 2), # Unigrams and bigrams
        stop_words='english', 
        top_n=5,
        seed_keywords=seed_keywords
    )
    
    all_keywords = []
    for doc_kws in extracted:
        # doc_kws is either a list of tuples (if single doc) or lists of lists of tuples
        # Handle the case where a single text might return just a list of tuples
        if not isinstance(doc_kws, list):
            doc_kws = [doc_kws]
            
        # Check if empty or if it's the specific tuple structure
        if len(doc_kws) == 0:
            all_keywords.append([])
        elif isinstance(doc_kws[0], tuple):
            all_keywords.append([kw[0] for kw in doc_kws])
        else:
            all_keywords.append([])
            
    return all_keywords

import re

def extract_countries(affiliation_str):
    """
    Extracts a list of unique countries from an affiliation string.
    """
    countries = set()
    if not pd.notna(affiliation_str) or not str(affiliation_str).strip():
        return []
        
    lines = str(affiliation_str).split('\n')
    for line in lines:
        parts = line.split(',')
        if parts:
            last_part = parts[-1].strip()
            # Remove trailing period
            if last_part.endswith('.'):
                last_part = last_part[:-1]
                
            # Some end with zip code then country, e.g., "FL 33620 USA"
            words = last_part.split()
            if words:
                potential_country = words[-1]
                # Common normalization
                if "China" in last_part:
                    potential_country = "China"
                elif "USA" in last_part:
                    potential_country = "USA"
                elif "UK" in last_part or "England" in last_part or "Scotland" in last_part or "Wales" in last_part:
                    potential_country = "UK"
                elif "Taiwan" in last_part:
                    potential_country = "Taiwan"
                else:
                    # just take the last alphabetic sequence
                    potential_country = re.sub(r'[^a-zA-Z\s]', '', last_part).strip()
                    if potential_country:
                        potential_country = potential_country.split()[-1]
                        
                if potential_country:
                    countries.add(potential_country.title() if potential_country not in ["USA", "UK"] else potential_country)
                    
    return list(countries)

def extract_institutions(affiliation_str):
    """
    Extracts a list of unique universities/institutions from an affiliation string.
    Looks for the organization name (second to last comma-separated segment or after the author name).
    """
    institutions = set()
    if not pd.notna(affiliation_str) or not str(affiliation_str).strip():
        return []

    # Skip the 'Corresponding Author' marker line, just parse all lines
    lines = str(affiliation_str).split('\n')
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Remove the "Author, Name (Corresponding Author), " prefix if present
        if '(Corresponding Author)' in line:
            idx = line.find('),')
            if idx != -1:
                line = line[idx+2:]
        # Split by comma; institution is typically at index 1 (after author) or first element
        parts = [p.strip() for p in line.split(',')]
        # Try to find the university/institute name heuristically
        for part in parts:
            lower = part.lower()
            if any(kw in lower for kw in ['univ', 'inst', 'lab', 'coll', 'acad', 'school', 'center',
                                           'centre', 'tech', 'polytec', 'hosp', 'dept', 'faculty']):
                # Clean up and normalize
                clean = part.strip()
                if len(clean) > 4:
                    institutions.add(clean)
                break
    return list(institutions)

def process_dataframe(df, keyword_source='title', topic=None):
    """
    Processes the raw DataFrame to add structured authors, keywords, cited references, and country lists.
    """
    if 'author' in df.columns:
        df['author_list'] = df['author'].apply(extract_authors)
    else:
        df['author_list'] = [[] for _ in range(len(df))]
        
    if 'affiliation' in df.columns:
        df['country_list'] = df['affiliation'].apply(extract_countries)
        df['institution_list'] = df['affiliation'].apply(extract_institutions)
    else:
        df['country_list'] = [[] for _ in range(len(df))]
        df['institution_list'] = [[] for _ in range(len(df))]
        
    if 'keywords' in df.columns:
        # Bibtex parser may have newline characters in keywords
        df['keyword_list'] = df['keywords'].apply(
            lambda x: [k.strip() for k in str(x).replace('\n', ' ').split(';')] if pd.notna(x) else []
        )
    else:
        df['keyword_list'] = [[] for _ in range(len(df))]
        
    if 'cited-references' in df.columns:
        # Bibtex parser keeps \n for each cited reference
        df['cited_references_list'] = df['cited-references'].apply(
            lambda x: [r.strip() for r in str(x).split('\n') if r.strip()] if pd.notna(x) else []
        )
    else:
        df['cited_references_list'] = [[] for _ in range(len(df))]
        
    return df
