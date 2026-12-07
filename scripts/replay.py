"""Recompute the December 2026 audit and controls using frozen observations."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
import csv
import json
import random
import re

from extraction import (
    comparison_key, extra_platforms, fixed_host_signal, legacy_tags, legacy_url,
    redirect_aliases, repaired_text_urls, strict_uri_recovery,
)
from check_doi_spellings import compare as compare_doi_spellings
from check_discovery_channels import compare as compare_discovery_channels

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'
ERAS = [(2010,2015), (2016,2020), (2021,2025)]


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8-sig'))


def read_csv(name):
    with (ROOT / name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def csv_result(name, rows):
    with (RESULTS / name).open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def check_inputs():
    for name, record in read_json('INPUT_PROVENANCE.json').items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT) and path.is_file(), name
        assert sha256(path.read_bytes()).hexdigest() == record['packaged_sha256'], name
    for name, digest in read_json('NEW_OBSERVATION_PROVENANCE.json')['hashes'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT), name
        assert sha256(path.read_bytes()).hexdigest() == digest, name


def identity(row):
    return row['venue'], int(row['year']), row['kind'], row['paper_id']


def summarize(papers, sets):
    n = len(papers)
    unknown = sum(r['extraction_ok'] != '1' for r in papers)
    k = sum(identity(r) in sets['strict'] for r in papers)
    result = {'n_pdfs':n, 'text_extraction_unknown':unknown, 'strict_k':k,
              'strict_pct':round(100*k/n,3), 'strict_pct_if_all_unknown_match':round(100*(k+unknown)/n,3)}
    for tag in ('strict_plus_3','strict_plus_5','parsed_host'):
        hits = sum(identity(r) in sets[tag] for r in papers)
        result[f'{tag}_k'] = hits
        result[f'{tag}_pct'] = round(100*hits/n,3)
    return result


def recent_program_rates(papers, sets, text_now, annotations):
    """Use track labels from the public program audit with each original PDF key."""
    source = read_csv('data/longitudinal/recent_program_types.csv')
    by_key = {(r['venue'], int(r['year']), r['legacy_kind'], r['paper_id']): r for r in source}
    assert len(by_key) == len(source) == 1169
    assert set(by_key) == {identity(r) for r in papers if int(r['year']) >= 2021}
    groups = defaultdict(list)
    for paper in papers:
        key = identity(paper)
        if key not in by_key:
            continue
        record = by_key[key]
        assert int(record['legacy_pattern_match']) == int(key in sets['strict'])
        assert record['historical_text_ok'] == paper['extraction_ok']
        venue, year, legacy_kind, _ = key
        if legacy_kind == 'full':
            groups[venue, str(year), 'legacy_path_full'].append(paper)
        if record['checked_kind'] == 'full':
            groups[venue, str(year), 'program_full'].append(paper)
            if year >= 2022:
                groups[venue, '2022-2025', 'program_full'].append(paper)
        if record['checked_kind'] in {'full', 'full_length_proxy'}:
            groups[venue, '2021-2025', 'program_full_plus_2021_length_proxy'].append(paper)
        if record['checked_kind'] in {'full', 'short', 'full_length_proxy', 'short_length_proxy', 'replicability'}:
            groups[venue, '2021-2025', 'main_papers_including_short_and_replication'].append(paper)
    rows = []
    for (venue, period, name), group in sorted(groups.items()):
        members = set(map(identity, group))
        rows.append({'venue': venue, 'period': period, 'selection': name, **summarize(group, sets),
                     'current_text_k': len(members & text_now),
                     'legacy_or_embedded_k': len(members & (sets['strict'] | annotations))})
    csv_result('l1_recent_program_rates.csv', rows)
    return [r for r in rows if r['period'] == '2022-2025' and r['selection'] == 'program_full']


def l3_observations(urls):
    # Repo parsing, cell ordering and shuffle reproduce the historical L3 code.
    references = defaultdict(list)
    for row in urls:
        if row['is_strict'] != '1':
            continue
        match = re.search(r'https?://github\.com/([^/?#]+)/([^/?#]+)', row['url'], re.I)
        if not match:
            continue
        owner, repo = match.groups()
        repo = repo.replace('.git','').rstrip('/')
        if len(repo) < 2 or repo.startswith('.'):
            continue
        year = int(row['year'])
        era = next((f'{lo}-{hi}' for lo,hi in ERAS if lo<=year<=hi),'?')
        references[(owner.lower(),repo.lower())].append((row['venue'],era))
    cells = defaultdict(list)
    for repo, venues in references.items():
        cells[min(venues)].append(repo)
    rng = random.Random(2026)
    expected = set()
    cell_rows = []
    for (venue,era), repos in sorted(cells.items()):
        rng.shuffle(repos)
        expected.update((venue,era,*repo) for repo in repos[:25])
        cell_rows.append({'venue':venue,'era':era,'repository_population':len(repos),'selected':min(len(repos),25)})
    rows = read_csv('data/longitudinal/l3_repo_audit.csv')
    assert expected == {(r['venue'],r['era'],r['owner'].lower(),r['repo'].lower()) for r in rows}
    csv_result('l3_cell_sampling.csv',cell_rows)
    output = []
    for lo,hi in ERAS:
        era=f'{lo}-{hi}'
        group=[row for row in rows if row['era']==era]
        visible=[row for row in group if row['exists']=='1']
        matches=sum(bool(row['license']) for row in visible)
        output.append({'era':era,'sampled':len(group),'resolving':len(visible),'license_text_matches':matches,
                       'match_pct':round(100*matches/len(visible),3), 'archive_phrase_matches':sum(int(r['archived']) for r in visible),
                       'stored_last_commit_field':sum(bool(r['last_commit']) for r in visible)})
    csv_result('l3_metadata.csv',output)
    false_match = [r['owner']+'/'+r['repo'] for r in rows if r['license']=='CC protocols.']
    assert false_match and len(references)==1246 and len(rows)==199
    assert [r['license_text_matches'] for r in output]==[20,24,34]
    return {'cited_repo_population':len(references),'sampled':len(rows),'http_statuses':dict(Counter(r['status'] for r in rows)),
            'literal_false_positive':{'saved_match':'CC protocols.','repos':false_match},'by_era':output}


def longitudinal():
    manifest=read_csv('data/longitudinal/corpus_manifest.csv')
    papers=[r for r in manifest if r['included']=='1']
    assert len(papers)==2775 and len(manifest)==2777
    assert len({identity(r) for r in papers})==len(papers)
    assert len([r for r in papers if r['pdf_sha256_at_check']])==2775
    ids={identity(r) for r in papers}
    urls=[r for r in read_csv('data/longitudinal/paper_urls.csv') if identity(r) in ids]
    strict_rows = []
    parsed = set()
    broader = defaultdict(set)
    for row in urls:
        k=identity(row)
        tags=legacy_tags(row['url'])
        assert bool(tags)==(row['is_strict']=='1')
        if tags:
            strict_rows.append(row)
        if fixed_host_signal(row['url']):
            parsed.add(k)
        for extra in extra_platforms(row['url']):
            broader[extra].add(k)
    strict = {identity(r) for r in strict_rows}
    assert strict == {identity(r) for r in papers if int(r['recorded_strict_url_count'])>0}
    sets = {'strict':strict, 'parsed_host':parsed, 'strict_plus_3':strict | set().union(*(broader[x] for x in ('caida','ripe_atlas','mlab'))),
            'strict_plus_5':strict | set().union(*broader.values())}
    assert (len(strict), len(parsed))==(1086,1085)
    assert sum(r['extraction_ok']!='1' for r in papers)==16
    strict_urls={r['url'] for r in strict_rows}
    codes = read_csv('data/longitudinal/l2_per_url.csv')
    assert len(codes)==1986 and strict_urls=={r['url'] for r in codes}
    l2_counts=Counter(r['klass'] for r in codes)
    assert (l2_counts['200_OK'],l2_counts['200_REDIRECT'],l2_counts['404_GONE'])==(1419,164,347)
    assert {r['status'] for r in codes if r['klass']=='404_GONE'}=={'404'}
    host_counts=Counter(legacy_tags(u)[0] for u in strict_urls)
    assert host_counts['github']==1900
    github_host = sum((urlsplit(u).hostname or '').endswith('.github.com') or urlsplit(u).hostname=='github.com' for u in strict_urls)
    year_groups=defaultdict(list)
    for r in papers:
        venue,year,_,_=identity(r)
        year_groups[(venue,year)].append(r)
    annotation_rows=read_csv('data/longitudinal/corpus_annotation_flags.csv')
    assert {identity(r):r['pdf_sha256'] for r in annotation_rows}=={identity(r):r['pdf_sha256_at_check'] for r in papers}
    ann_strict={identity(r) for r in annotation_rows if r['strict_uri_flag']=='1'}
    ann_wide={identity(r) for r in annotation_rows if r['wider_uri_flag']=='1'}
    incomplete={identity(r) for r in annotation_rows if r['annotation_extraction_ok']!='1'}
    channel_results=[]
    for (venue,year), group in sorted(year_groups.items()):
        for kind in ('all','full'):
            members={identity(r) for r in group if kind=='all' or r['kind']==kind}
            if members:
                channel_results.append({'venue':venue,'year':year,'paper_types':kind,'n_pdfs':len(members),
                                        'annotation_scan_failed':len(members & incomplete),
                                        'text_strict_k':len(members & strict), 'embedded_strict_k':len(members & ann_strict),
                                        'strict_union_k':len(members & (strict|ann_strict)), 'strict_added_by_embedded':len(members & (ann_strict-strict)),
                                        'text_wider_k':len(members & sets['strict_plus_5']),
                                        'wider_union_k':len(members & (sets['strict_plus_5']|ann_wide))})
    csv_result('l1_annotation_sensitivity.csv', channel_results)
    fresh_rows=read_csv('data/longitudinal/current_text_replay.csv')
    assert {identity(r):r['pdf_sha256'] for r in fresh_rows}=={identity(r):r['pdf_sha256_at_check'] for r in papers}
    old_by_id={identity(r):r for r in papers}
    fresh_by_id={identity(r):r for r in fresh_rows}
    def state(ok, count):
        if ok!='1':
            return 'unknown'
        return 'match' if int(count)>0 else 'no_match'
    transitions=Counter((state(old['extraction_ok'],old['recorded_strict_url_count']),
                         state(fresh_by_id[k]['fresh_extraction_ok'],fresh_by_id[k]['fresh_strict_count']))
                        for k,old in old_by_id.items())
    csv_result('l1_text_transitions.csv',[{'historical':a,'fresh':b,'papers':transitions[a,b]}
               for a in ('match','no_match','unknown') for b in ('match','no_match','unknown')])
    changed=[]
    for paper_id,row in fresh_by_id.items():
        old=old_by_id[paper_id]
        if old['extraction_ok']!='1' or row['fresh_extraction_ok']!='1':
            continue
        if (paper_id in strict) != (int(row['fresh_strict_count'])>0):
            changed.append({**row,'historical_strict_count':old['recorded_strict_url_count']})
    csv_result('l1_fresh_text_changed_flags.csv',changed)
    fresh_unknown=sum(row['fresh_extraction_ok']!='1' for row in fresh_rows)
    fresh_positive=sum(int(row['fresh_strict_count'] or 0)>0 for row in fresh_rows)
    year_rows=[]
    for (venue,year), group in sorted(year_groups.items()):
        for name, accepted in [('all',None),('full',{'full'}),('full_or_short',{'full','short'})]:
            subset=[r for r in group if accepted is None or r['kind'] in accepted]
            if subset:
                year_rows.append({'venue':venue,'year':year,'paper_types':name,**summarize(subset,sets)})
    assert len(year_groups)==46
    base_year={(r['venue'],int(r['year'])):(int(r['k']),int(r['n'])) for r in read_csv('data/longitudinal/l1_per_year.csv')}
    assert {(r['venue'],r['year']):(r['strict_k'],r['n_pdfs']) for r in year_rows if r['paper_types']=='all'}==base_year
    csv_result('l1_venue_year.csv',year_rows)
    era_rows=[]
    for venue in ('IMC','SIGCOMM','NSDI'):
        for lo,hi in ERAS:
            group=[r for r in papers if r['venue']==venue and lo<=int(r['year'])<=hi]
            for name, accepted in [('all',None),('full',{'full'}),('full_or_short',{'full','short'})]:
                subset=[r for r in group if accepted is None or r['kind'] in accepted]
                if subset:
                    era_rows.append({'venue':venue,'era':f'{lo}-{hi}','paper_types':name,**summarize(subset,sets)})
    base_era={(r['venue'],r['era']):(int(r['k']),int(r['n'])) for r in read_csv('data/longitudinal/l1_per_era.csv')}
    assert {(r['venue'],r['era']):(r['strict_k'],r['n_pdfs']) for r in era_rows if r['paper_types']=='all'}==base_era
    csv_result('l1_venue_era.csv',era_rows)
    recent_full = [r for r in era_rows if r['era']=='2021-2025' and r['paper_types']=='full']
    assert [(r['strict_k'],r['n_pdfs'],r['strict_plus_3_k']) for r in recent_full]==[(186,285,219),(207,313,213),(286,427,293)]
    kind_rows=[]
    for venue in ('IMC','SIGCOMM','NSDI'):
        recent=[r for r in papers if r['venue']==venue and int(r['year'])>=2021]
        for kind in sorted({r['kind'] for r in recent}):
            kind_rows.append({'venue':venue,'kind':kind,**summarize([r for r in recent if r['kind']==kind],sets)})
    csv_result('l1_recent_by_kind.csv',kind_rows)
    recent_ranges = [{
        'venue':venue,
        'min_year_pct':min(r['strict_pct'] for r in year_rows if r['venue']==venue and r['paper_types']=='full' and r['year']>=2021),
        'max_year_pct':max(r['strict_pct'] for r in year_rows if r['venue']==venue and r['paper_types']=='full' and r['year']>=2021),
    } for venue in ('IMC','SIGCOMM','NSDI')]
    return {'paper_count':len(papers),'venue_year_cells':len(year_groups),'legacy_positive_papers':len(strict),'parsed_host_positive_papers':len(parsed),
            'annotation_channel':{'scan_ok':len(annotation_rows)-len(incomplete),'embedded_strict_k':len(ann_strict),
                                  'text_or_embedded_strict_k':len(strict|ann_strict),'strict_added_by_embedded':len(ann_strict-strict),
                                  'text_or_embedded_wider_k':len(sets['strict_plus_5']|ann_wide),
                                  'recovered_strict_annotation_among_text_unknown':sum(r['extraction_ok']!='1' and identity(r) in ann_strict for r in papers)},
            'current_text_replay':{'successful':len(fresh_rows)-fresh_unknown,'unknown':fresh_unknown,
                                   'strict_k':fresh_positive,'both_extraction_succeeded_flag_changes':len(changed),
                                   'gains':sum(int(r['fresh_strict_count'])>0 for r in changed),
                                   'losses':sum(int(r['fresh_strict_count'])==0 for r in changed)},
            'l1_recent_all': [r for r in era_rows if r['era']=='2021-2025' and r['paper_types']=='all'],
            'l1_recent_full_legacy_path':recent_full,'l1_recent_full_annual_ranges_legacy_path':recent_ranges,
            'l1_2022_2025_program_full':recent_program_rates(
                papers,sets,{identity(r) for r in fresh_rows if int(r['fresh_strict_count'] or 0)>0},ann_strict),
            'l1_added_platform_papers':{name:len(values-strict) for name,values in sorted(broader.items())},
            'l2_total':len(codes),'l2_counts':dict(sorted(l2_counts.items())),
            'first_tag_host_counts':dict(sorted(host_counts.items())), 'github_parsed_host_count_in_legacy_pool':github_host,
            'real_hostname_mismatches': sorted(u for u in strict_urls if 'github' in legacy_tags(u) and (urlsplit(u).hostname or '')!='github.com' and not (urlsplit(u).hostname or '').endswith('.github.com')),
            'l3':l3_observations(urls)}


def source_target():
    path='data/source_target/'
    occurrences=read_json(path+'occurrence_audit.json')
    classified=read_csv(path+'selection_frame.csv')
    rows=read_json(path+'paired_probe_results.json')
    extraction={r['sample_id']:r for r in read_json(path+'paired_extraction_replay.json')}
    content={r['sample_id']:r for r in read_json(path+'content_identity_results.json')}
    pool=[r for r in classified if r['evidence_class']=='unique_target_and_visible_anchor'
          and all(urlsplit(r[key]).hostname in ('github.com','www.github.com') for key in ('url','exact_target'))]
    selection=sorted(pool,key=lambda r:sha256(('20260916-probe|'+r['url']).encode()).hexdigest())[:20]
    assert len(classified)==347 and len(pool)==120 and len(rows)==20
    assert [(r['url'],r['exact_target']) for r in selection]==[(r['original_extracted_url'],r['exact_embedded_target']) for r in rows]
    selected=[]
    for r in rows:
        i=r['sample_id']
        def final_get(variant):
            return [o for o in r['observations'] if o['method']=='GET' and o['variant']==variant][-1]
        original,exact=(final_get(key) for key in ('original','exact_original_target'))
        reproduced=all(extraction[i]['engines'][name]['short_url_produced'] for name in ('pymupdf','poppler'))
        check=content.get(i,{})
        identified=bool(check.get('repository_matches') and check.get('identity_outcome')!='unconfirmed' and not check.get('login_or_soft404_title'))
        different=original['status']==404 and exact['status']==200
        selected.append({'sample_id':i,'venue':r['evidence']['venue'],'year':r['evidence']['year'],
                         'paper_id':r['evidence']['paper_id'],'original':r['original_extracted_url'],'exact':r['exact_embedded_target'],
                         'prefix_status':original['status'],'target_status':exact['status'],'prefix_utc':original['utc'],'target_utc':exact['utc'],
                         'status_reversal':int(different),'prefix_reproduced_by_both':int(reproduced),
                         'page_identity_confirmed':int(identified),'all_three':int(different and reproduced and identified)})
    counts={'paper_url_relationships':len(occurrences),
            'paper_url_pairs_with_unique_target_and_anchor':sum(r['evidence_class']=='unique_target_and_visible_anchor' for r in occurrences),
            'unique_urls_with_global_unique_target_and_anchor':sum(r['evidence_class']=='unique_target_and_visible_anchor' for r in classified),
            'eligible_urls':len(pool),'selected_pairs':len(selected), 'distinct_pdfs':len({(r['venue'],r['year'],r['paper_id']) for r in selected}),
            'status_reversals':sum(r['status_reversal'] for r in selected), 'reversal_and_two_engine_replay':sum(r['status_reversal']*r['prefix_reproduced_by_both'] for r in selected),
            'reversal_and_identity':sum(r['status_reversal']*r['page_identity_confirmed'] for r in selected),'all_three':sum(r['all_three'] for r in selected)}
    assert list(counts.values())==[379,142,124,120,20,17,17,14,16,13]
    csv_result('source_target_control.csv',selected)
    return counts


def benchmark():
    path='data/matched/'
    cohort=read_json(path+'cohort.json')
    rank=lambda row:sha256((cohort['seed']+row['paper_id']).encode()).hexdigest()
    eligible=cohort['eligible_frame']
    assert len(eligible)==62 and all(rank(r)==r['selection_sha256'] for r in eligible)
    assert [r['identity'] for r in sorted(eligible,key=rank)[:24]]==[r['identity'] for r in cohort['selected']]
    aliases=redirect_aliases(read_json(path+'observed_aliases.json'))
    def canonical(url):
        if url.startswith('INVALID:'):
            return url
        key=comparison_key(url)
        return aliases.get(key,key) if key else 'INVALID:'+url.strip()
    columns=defaultdict(set)
    for row in read_json(path+'prediction_ledger.json'):
        columns[row['method']].add((row['paper_id'],canonical(row['comparison_url'])))
    methods={'LLM workflow':columns['saved_llm'],'script workflow':columns['imc_v6'],
             'URI-only control':columns['imc_uri_control'], 'mix workflow':columns['imc_uri_control'] | columns['saved_llm'],
             'federer 2022':columns['federer_fulltext']}
    workflows={'llm_workflow':'LLM workflow','script_workflow':'script workflow','mix_workflow':'mix workflow','federer_2022':'federer 2022'}
    for workflow, records in read_json(path+'workflow_predictions.json')['records'].items():
        assert {(r['paper_id'],canonical(r['comparison_url'])) for r in records}==methods[workflows[workflow]]
    # Check that source-specified targets match the stored roles and prediction flags.
    target_rows=read_csv(path+'targets.csv')
    reference={(r['paper_id'],canonical(r['source_url'])):r for r in target_rows}
    confirmed={pair:r['stratum'] for pair,r in reference.items() if r['access']=='content_confirmed'}
    assert Counter(confirmed.values())=={'author':11,'used_data':11}
    for stratum, name in [('author','author_content_review.json'),('used_data','secondary_data_content_review.json')]:
        checks=read_json(path+name)
        positives={(r['paper_id'],canonical(r['url'])) for r in checks if r['access_label']=='content_confirmed'}
        assert positives=={pair for pair,role in confirmed.items() if role==stratum}
        assert all((r.get('proof_observation') or {}).get('sample_bytes',0)>0
                   for r in checks if r['access_label']=='content_confirmed')
    assert all(int(r[key])==(pair in methods[value]) for pair,r in reference.items() for key,value in workflows.items())
    roles=defaultdict(set)
    source_labels=read_csv(path+'adjudicated_roles.csv')
    assert len(source_labels)==948
    for r in source_labels:
        roles[r['paper_id'],canonical(r['url'])].add(r['role'])
    annotations={r['paper_id']:[a['url'] for a in r['annotations']] for r in read_json(path+'annotations.json')}
    control_rows=[]
    repairs=[]
    controls=defaultdict(set)
    for paper in read_json(path+'predictions_frozen.json')['methods']:
        pid=paper['paper_id']
        packed=read_json(path+f'layout_{pid}.json')
        strict_in_text={legacy_url(url) for url in packed['visible_tokens'] if legacy_tags(legacy_url(url))}
        assert strict_in_text==set(paper['imc_v6']),pid
        uri_replay, replaced=strict_uri_recovery(paper['imc_v6'],annotations[pid])
        assert uri_replay==set(paper['imc_uri_control']),pid
        assert set(replaced)=={(r['prefix'],r['exact_annotation_target']) for r in paper['uri_prefix_replacements']},pid
        clean=lambda urls:{(pid,canonical(url)) for url in urls if comparison_key(url)}
        raw=clean(packed['visible_tokens']); uris=clean(annotations[pid])
        recovered=repaired_text_urls(packed)
        joined=clean(r['joined_url'] for r in recovered)
        repairs.extend({'paper_id':pid,**r} for r in recovered)
        groups={'host-agnostic text':raw,'host-agnostic text + line repair':raw | joined,
                'host-agnostic PDF URI':uris,'host-agnostic combined control':raw | joined | uris}
        for name,pairs in groups.items():
            controls[name].update(pairs)
        for target, role in confirmed.items():
            if target[0]==pid:
                control_rows.append({'paper_id':pid,'role':role,'source_url':reference[target]['source_url'],
                                     'original_text':int(target in raw),'line_repair':int(target in joined),'pdf_uri':int(target in uris),
                                     'combined':int(target in groups['host-agnostic combined control'])})
    if repairs:
        csv_result('line_repair_candidates.csv',repairs)
    csv_result('deterministic_target_hits.csv',control_rows)
    detailed=[]
    summary=[]
    role_counts=[]
    published=[]
    for name, pairs in {**methods,**controls}.items():
        categories=Counter()
        for pid,url in sorted(pairs):
            r=reference.get((pid,url))
            source_roles=roles.get((pid,url),set())
            if r:
                category=r['stratum']+'_'+('confirmed' if r['access']=='content_confirmed' else 'not_confirmed')
            elif source_roles:
                category=';'.join(sorted(source_roles))
            elif url.startswith('INVALID:'):
                category='invalid_url_string'
            else:
                category='unmatched_to_source_census'
            categories[category]+=1
            detailed.append({'method':name,'paper_id':pid,'canonical_url':url,'category':category,'source_roles':';'.join(sorted(source_roles))})
        n=len(pairs)
        role_counts.extend({'method':name,'category':category,'n_candidate_pairs':count}
                           for category,count in sorted(categories.items()))
        author=categories['author_confirmed']
        data=categories['used_data_confirmed']
        summary.append({'method':name,'candidate_pairs':n,'author_confirmed':author,'author_recall_pct':round(100*author/11,2),
                        'used_data_confirmed':data,'used_data_recall_pct':round(100*data/11,2),
                        'author_confirmed_per_returned_pct':round(100*author/n,2),'data_confirmed_per_returned_pct':round(100*data/n,2),
                        'returned_author_source_match':author+categories['author_not_confirmed'],
                        'returned_data_source_match':data+categories['used_data_not_confirmed'],
                        'source_matched_non_target':sum(v for k,v in categories.items() if k not in {'author_confirmed','author_not_confirmed','used_data_confirmed','used_data_not_confirmed','invalid_url_string','unmatched_to_source_census'}),
                        'invalid_url_string':categories['invalid_url_string'],'unmatched_to_source_census':categories['unmatched_to_source_census']})
        if name in methods:
            published.append((n,author,data))
    assert published==[(15,6,3),(47,8,2),(47,9,2),(53,10,5),(592,9,7)]
    csv_result('matched_results.csv',summary)
    csv_result('candidate_roles_by_method.csv',detailed)
    csv_result('candidate_role_counts.csv',role_counts)
    unique=[]
    for pair,stratum in sorted(confirmed.items()):
        hits=[name for name, p in methods.items() if pair in p]
        unique.append({'paper_id':pair[0],'stratum':stratum,'source_url':reference[pair]['source_url'],
                       'reported_hit_methods':' | '.join(hits),
                       'llm_addition_over_restricted_uris':int(pair in methods['mix workflow'] - methods['URI-only control']),
                       'mix_hit_federer_miss':int(pair in methods['mix workflow'] - methods['federer 2022']),
                       'federer_hit_mix_miss':int(pair in methods['federer 2022'] - methods['mix workflow']),
                       'new_deterministic_combined_hit':int(pair in controls['host-agnostic combined control'])})
    csv_result('confirmed_target_comparison.csv',unique)
    p23_removed=[]
    all_used_data={(pid,url) for (pid,url),role in confirmed.items() if role=='used_data'}
    used_data_elsewhere={pair for pair in all_used_data if pair[0]!='P23'}
    for name,pairs in methods.items():
        p23_removed.append({'method':name,'input_hits_without_P23':len(pairs & used_data_elsewhere),
                           'input_reference_without_P23':len(used_data_elsewhere)})
    csv_result('used_data_without_p23.csv',p23_removed)
    compared_methods={**methods,**controls}
    matched_scopes=[
        ('original_third_party_data',set()),
        ('omit_context_and_operational_metadata',{'www.cidr-report.org','www.peeringdb.com'}),
        ('omit_also_peer_list_metadata',{'www.cidr-report.org','www.peeringdb.com','www.routeviews.org'}),
    ]
    role_scope=[]
    for name, omitted in matched_scopes:
        retained={pair for pair in all_used_data if (urlsplit(reference[pair]['source_url']).hostname or '') not in omitted}
        for method in ('mix workflow','federer 2022','host-agnostic combined control'):
            hits=compared_methods[method] & retained
            role_scope.append({'reference_scope':name,'method':method,'hits':len(hits),'reference_entries':len(retained),
                               'omitted_hosts':';'.join(sorted(omitted))})
    csv_result('used_data_role_sensitivity.csv',role_scope)
    return {'paper_count':len(cohort['selected']),'eligible':len(eligible),'labeled_source_candidates':len(source_labels),
            'initial_role_disagreements':sum(r['reference_a_role']!=r['reference_b_role'] for r in source_labels),
            'source_refs_by_role':dict(Counter(r['stratum'] for r in target_rows)),
            'confirmed_refs_by_role':dict(Counter(confirmed.values())),
            'confirmed_used_data_papers':len({p for (p,_), role in confirmed.items() if role=='used_data'}),
            'shale_deterministic_checks':next(r for r in control_rows if r['paper_id']=='P22' and 'reconfigurable-networks' in r['source_url']),
            'methods':summary,'used_data_without_p23':p23_removed}


def saved_batch_sensitivity():
    path = 'data/matched/'
    papers = {r['benchmark_paper_id']:r for r in read_json(path+'cohort.json')['selected']}
    aliases = redirect_aliases(read_json(path+'observed_aliases.json'))

    def pair(pid, url):
        key = comparison_key(url)
        return pid, aliases.get(key, key) if key else 'INVALID:'+url.strip()

    ledger = read_json(path+'prediction_ledger.json')
    restricted = {pair(r['paper_id'],r['comparison_url']) for r in ledger if r['method']=='imc_uri_control'}
    original = {pair(r['paper_id'],r['comparison_url']) for r in ledger if r['method']=='saved_llm'}
    targets = defaultdict(set)
    for r in read_csv(path+'targets.csv'):
        if r['access']=='content_confirmed':
            targets[r['stratum']].add(pair(r['paper_id'],r['source_url']))
    output = []
    for batch in read_json(path+'saved_response_batches.json')['batches']:
        pids = {r['paper_id'] for r in batch['papers']}
        assert len(pids)==len(batch['papers'])==batch['selected_overlap']
        suggestions = set()
        for r in batch['papers']:
            pid = r['paper_id']
            assert r['source_pdf_sha256']==papers[pid]['pdf_sha256']
            assert r['rank_sha256']==papers[pid]['selection_sha256']
            if batch['is_table_batch']:
                assert r['batch_record_sha256_canonical_json']==papers[pid]['llm_record_sha256_canonical_json']
            suggestions.update(pair(pid,url) for url in r['llm_literal_urls'])
        if pids != set(papers):
            continue  # A partial archive has a different reference population.
        if batch['is_table_batch']:
            assert suggestions==original
        for method, pairs in [('LLM workflow',suggestions),('mix workflow',suggestions | restricted)]:
            output.append({'archive_sha256':batch['batch_sha256'],'table2_archive':int(batch['is_table_batch']),
                           'papers':len(pids),'method':method,'candidates':len(pairs),
                           'author_hits':len(pairs & targets['author']),'author_entries':len(targets['author']),
                           'third_party_hits':len(pairs & targets['used_data']),'third_party_entries':len(targets['used_data'])})
    assert len(output)==6
    return output


def main():
    check_inputs()
    results={'status':'PASS','longitudinal':longitudinal(),'source_target':source_target(),'matched':benchmark()}
    doi_summary, doi_rows = compare_doi_spellings(ROOT)
    csv_result('doi_spelling_matches.csv', doi_rows)
    (RESULTS/'doi_spelling_summary.json').write_text(json.dumps(doi_summary,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    csv_result('discovery_channels.csv', compare_discovery_channels(ROOT))
    csv_result('saved_batch_sensitivity.csv', saved_batch_sensitivity())
    (RESULTS/'replay_summary.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS: input hashes, longitudinal and repository counts, selection and paired outcomes, original benchmark and new controls.')
    print('Paper count:',results['longitudinal']['paper_count'])
    print('Source-target control:',results['source_target'])
    for row in results['matched']['methods']:
        print(row['method'],row['candidate_pairs'],str(row['author_confirmed'])+'/11',str(row['used_data_confirmed'])+'/11')


if __name__=='__main__':
    main()
