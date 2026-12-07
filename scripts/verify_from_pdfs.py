"""Optional source replay using lawfully acquired project PDFs, Poppler and PyMuPDF."""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import subprocess

import fitz

from extraction import comparison_key, pack_layout
from federer_adapter import extract_urls

PACKAGE = Path(__file__).resolve().parents[1]
DATA = PACKAGE / 'data/matched'


def load(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project_root', type=Path, help='Read only PDF files named by the frozen 24-paper cohort under this root')
    source_root = parser.parse_args().project_root.resolve()
    rows = load('cohort.json')['selected']
    annotations = {r['paper_id']:r['annotations'] for r in load('annotations.json')}
    external = {r['paper_id']:r for r in load('external_predictions_frozen.json')['records']}
    verified = []
    for row in rows:
        pid = row['benchmark_paper_id']
        pdf = (source_root / row['pdf']).resolve()
        if not pdf.is_relative_to(source_root):
            raise ValueError(f'Input leaves project: {row["pdf"]}')
        assert sha256(pdf.read_bytes()).hexdigest() == row['pdf_sha256'], (pid,'PDF hash')
        uri_pairs = set()
        with fitz.open(pdf) as doc:
            for p, page in enumerate(doc, 1):
                for link in page.get_links():
                    uri = link.get('uri','')
                    if comparison_key(uri):
                        uri_pairs.add((p,uri))
        assert uri_pairs == {(r['page'],r['url']) for r in annotations[pid]}, (pid,'PDF URI list')
        layout = subprocess.run(['pdftotext','-layout',str(pdf),'-'],capture_output=True,check=True,timeout=60).stdout
        # Text-mode reading of the original saved output normalized CRLF to LF.
        text = layout.decode('utf-8',errors='replace').replace('\r\n','\n')
        packaged = load(f'layout_{pid}.json')
        assert pack_layout(text) == {k:v for k,v in packaged.items() if k!='paper_id'}, (pid,'Poppler candidate text')
        assert sorted(set(extract_urls(text))) == external[pid]['federer_fulltext'], (pid,'Federer candidates')
        verified.append({'paper_id':pid,'pdf_hash':True,'pdf_annotations':True,'text_tokenization':True,
                         'federer_text_predictions':True,'frozen_layout_bytes_equal':sha256(layout).hexdigest()==external[pid]['input_sha256']})
    report = {'status':'PASS','pdf_count':len(verified),'checks':verified}
    (PACKAGE/'results/source_input_verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: {len(verified)} PDFs, embedded URI sets, layout token inputs and Federer extraction outputs.')


if __name__ == '__main__':
    main()
