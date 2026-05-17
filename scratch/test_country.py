import bibtexparser
import re

def extract_countries(affiliation_str):
    countries = set()
    if not affiliation_str:
        return []
    lines = affiliation_str.split('\n')
    for line in lines:
        parts = line.split(',')
        if parts:
            last_part = parts[-1].strip()
            # Remove trailing period
            if last_part.endswith('.'):
                last_part = last_part[:-1]
            # Some end with zip code then country, e.g., "FL 33620 USA"
            # Just take the last word if it contains no numbers, else try to find country
            words = last_part.split()
            if words:
                potential_country = words[-1]
                if "China" in last_part:
                    potential_country = "China"
                elif "USA" in last_part:
                    potential_country = "USA"
                elif "UK" in last_part or "England" in last_part or "Scotland" in last_part:
                    potential_country = "UK"
                elif "Taiwan" in last_part:
                    potential_country = "Taiwan"
                else:
                    # just take the last alphabetic sequence
                    potential_country = re.sub(r'[^a-zA-Z\s]', '', last_part).strip()
                    if potential_country:
                        potential_country = potential_country.split()[-1]
                if potential_country:
                    countries.add(potential_country)
    return list(countries)

with open('../savedrecs_filtered.bib', 'r') as f:
    db = bibtexparser.load(f)

for i in range(min(5, len(db.entries))):
    entry = db.entries[i]
    aff = entry.get('affiliation', '')
    print(extract_countries(aff))
