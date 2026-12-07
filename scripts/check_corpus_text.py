"""Compare fresh Poppler pointer flags to the saved historical flags."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import file_digest
from pathlib import Path
import subprocess

from extraction import V6_URL, legacy_tags, legacy_url

PACKAGE = Path(__file__).resolve().parents[1]


def check(source_root, record):
    pdf = (source_root / record['pdf_relpath']).resolve()
    if not pdf.is_relative_to(source_root):
        raise ValueError('PDF outside source root')
    with pdf.open('rb') as stream:
        digest = file_digest(stream,'sha256').hexdigest()
    if digest != record['pdf_sha256_at_check']:
        raise ValueError(f"PDF does not match the manifest: {record['paper_id']}")
    row = {k:record[k] for k in ('venue','year','kind','paper_id')}
    try:
        text = subprocess.run(['pdftotext','-layout',str(pdf),'-'], capture_output=True,
                              check=True, timeout=60).stdout.decode('utf-8','replace')
        urls = {legacy_url(m[0]) for m in V6_URL.finditer(text)}
        eligible = {url for url in urls if len(url)>10 and '.' in url}
        row.update(fresh_extraction_ok=1,fresh_unique_tokens_before_filter=len(urls),
                   fresh_unique_urls=len(eligible),fresh_strict_count=sum(bool(legacy_tags(url)) for url in eligible))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        row.update(fresh_extraction_ok=0,fresh_unique_tokens_before_filter='',fresh_unique_urls='',fresh_strict_count='')
    row['pdf_sha256']=digest
    return row


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project_root',type=Path)
    cli.add_argument('--workers',type=int,default=8)
    config = cli.parse_args()
    source_root=config.project_root.resolve()
    version = subprocess.run(['pdftotext','-v'],capture_output=True,check=True,text=True).stderr.splitlines()[0]
    with (PACKAGE/'data/longitudinal/corpus_manifest.csv').open(encoding='utf-8-sig',newline='') as stream:
        papers=[r for r in csv.DictReader(stream) if r['included']=='1']
    with ThreadPoolExecutor(max_workers=config.workers) as pool:
        rows=[]
        for row in pool.map(lambda record: check(source_root,record),papers):
            rows.append(row)
            if len(rows)%500==0:
                print(f'Compared {len(rows)}/{len(papers)} layout texts',flush=True)
    with (PACKAGE/'data/longitudinal/current_text_replay.csv').open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f"{version}: {sum(r['fresh_extraction_ok'] for r in rows)}/{len(rows)} successfully processed.")


if __name__=='__main__':
    main()
