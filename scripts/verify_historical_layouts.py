"""Verify saved layout texts against the distributed paper-level audit, offline."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from extraction import V6_URL, legacy_tags, legacy_url

ROOT = Path(__file__).resolve().parents[1] / 'data/longitudinal'
ID = ('venue','year','kind','paper_id')


def load(name):
    with (ROOT/name).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layout_directory',type=Path,help='Directory containing the three venue_extracted_text folders')
    folder = parser.parse_args().layout_directory.resolve()
    selected = defaultdict(set)
    for row in load('paper_urls.csv'):
        if row['is_strict']=='1':
            selected[tuple(row[k] for k in ID)].add(row['url'])
    checked = 0
    for r in load('historical_layout_index.csv'):
        if not r['snapshot']:
            assert r['historical_text_ok']=='0'
            continue
        file = (folder/r['snapshot']).resolve()
        assert file.is_relative_to(folder)
        raw = file.read_bytes()
        assert sha256(raw).hexdigest()==r['layout_sha256'], r['paper_id']
        text = raw.decode('utf-8',errors='replace')
        urls = {legacy_url(token) for token in V6_URL.findall(text)}
        eligible = {u for u in urls if len(u)>10 and '.' in u}
        strict = {u for u in eligible if legacy_tags(u)}
        assert len(text)==int(r['historical_text_chars']) and len(eligible)==int(r['historical_unique_urls'])
        assert strict==selected[tuple(r[k] for k in ID)], r['paper_id']
        checked+=1
    print(f'Verified character counts, distinct URL counts and exact selected sets in {checked} historical texts.')


if __name__=='__main__':
    main()
