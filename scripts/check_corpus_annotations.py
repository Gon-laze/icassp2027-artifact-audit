"""Count PDF-annotation pointer matches using the current copies in the corpus manifest."""
import argparse
import csv
import fitz
from concurrent.futures import ProcessPoolExecutor
from hashlib import file_digest
from pathlib import Path

from extraction import extra_platforms, legacy_tags, legacy_url

PACKAGE = Path(__file__).resolve().parents[1]


def check(args):
    source_root, record = args
    location = (source_root / record['pdf_relpath']).resolve()
    if not location.is_relative_to(source_root):
        raise ValueError('PDF is outside the supplied source directory')
    with location.open('rb') as stream:
        digest = file_digest(stream,'sha256').hexdigest()
    if digest != record['pdf_sha256_at_check']:
        raise ValueError(f"PDF does not match the manifest: {record['paper_id']}")
    entry = {k:record[k] for k in ('venue','year','kind','paper_id')}
    try:
        with fitz.open(location) as doc:
            urls = {legacy_url(link['uri']) for page in doc for link in page.get_links()
                    if link.get('uri','').lower().startswith(('http://','https://'))}
        entry.update(annotation_extraction_ok=1, unique_web_uris=len(urls),
                     strict_uri_flag=int(any(legacy_tags(u) for u in urls)),
                     wider_uri_flag=int(any(legacy_tags(u) or extra_platforms(u) for u in urls)),
                     pdf_sha256=digest)
    except (RuntimeError,ValueError):
        entry.update(annotation_extraction_ok=0, unique_web_uris='', strict_uri_flag='',
                     wider_uri_flag='', pdf_sha256=digest)
    return entry


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project_root', type=Path)
    cli.add_argument('--workers', type=int, default=4)
    args=cli.parse_args()
    with (PACKAGE/'data/longitudinal/corpus_manifest.csv').open(encoding='utf-8-sig',newline='') as stream:
        papers=[r for r in csv.DictReader(stream) if r['included']=='1']
    source_root=args.project_root.resolve()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows=[]
        for r in pool.map(check, ((source_root,r) for r in papers), chunksize=8):
            rows.append(r)
            if len(rows)%500==0:
                print(f'Compared {len(rows)}/{len(papers)} PDF annotations',flush=True)
    with (PACKAGE/'data/longitudinal/corpus_annotation_flags.csv').open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f"PDF annotation scan complete: {sum(r['annotation_extraction_ok'] for r in rows)}/{len(rows)} read successfully.")


if __name__=='__main__':
    main()
