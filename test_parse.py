import bibtexparser
with open('../savedrecs_filtered.bib', 'r') as f:
    db = bibtexparser.load(f)
if len(db.entries) > 0:
    print("Keywords:", repr(db.entries[0].get('keywords', '')))
    print("Cited-References:", repr(db.entries[0].get('cited-references', '')))
