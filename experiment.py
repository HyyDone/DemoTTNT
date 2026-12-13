"""python experiment.py train | evaluate [--demo]"""
import argparse
import hashlib
import json
import platform
import random
import shutil
import statistics
import tempfile
from pathlib import Path
from time import perf_counter_ns

from dotenv import load_dotenv

import db
from catalog import FIXTURES, AREAS, AMENITIES
from data_gen import DATA
from nlp.models import ART, CRF, HMM, load_models
from nlp.shared import TYPES, extract, merge, tokenize

SEED = 2026


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def corpus():
    samples = [json.loads(line) for line in (DATA/'bio.jsonl').read_text(encoding='utf8').splitlines()]
    ids, texts = set(), set()
    for x in samples:
        x['offsets'] = tokenize(x['text'])
        if (x['id'] in ids or x['text'] in texts or not x['tokens']
            or x['tokens'] != [t['text'] for t in x['offsets']] or len(x['tokens'])!=len(x['tags'])):
            raise ValueError(f"Mẫu trùng hoặc sai token: {x['id']}")
        ids.add(x['id'])
        texts.add(x['text'])
        prev = 'O'
        for tag in x['tags']:
            if tag!='O' and (tag[:2] not in ('B-','I-') or tag[2:] not in TYPES
                             or tag.startswith('I-') and prev[2:]!=tag[2:]):
                raise ValueError(f"BIO không hợp lệ: {x['id']}")
            prev = tag
    return samples


def split(samples):
    groups = sorted({x['group'] for x in samples})
    random.Random(SEED).shuffle(groups)
    a,b = round(.70*len(groups)), round(.85*len(groups))
    return dict(train=groups[:a],validation=groups[a:b],test=groups[b:])


def partition(samples,groups):
    return [x for x in samples if x['group'] in groups]


def scores(hit,found,total):
    return dict(precision=hit/found if found else 0, recall=hit/total if total else 0,
                f1=2*hit/(found+total) if found+total else 0,correct=hit,predicted=found,support=total)


def measure(model, samples, timing=False):
    gold, pred, errors, latency = set(),set(),[],[]
    exact = 0
    if timing:
        for x in samples[:12]:
            model.predict(x['tokens'])
    for x in samples:
        start = perf_counter_ns()
        tags = model.predict(x['tokens'])
        latency.append((perf_counter_ns()-start)/1e6)
        expected = merge(x['text'],x['offsets'],x['tags'])
        actual = merge(x['text'],x['offsets'],tags)
        for spans,group in [(expected,gold),(actual,pred)]:
            group.update((x['id'],s['start'],s['end'],s['type']) for s in spans)
        if expected==actual:
            exact += 1
        elif len(errors)<8:
            errors.append(dict(id=x['id'],text=x['text'],gold=expected,predicted=actual))
    hits = gold & pred
    per_type = {kind:scores(*(sum(t[-1]==kind for t in pool) for pool in (hits,pred,gold))) for kind in TYPES}
    result = dict(micro=scores(len(hits),len(pred),len(gold)),per_type=per_type,
                  exact=exact/len(samples),exact_count=exact,errors=errors)
    if timing:
        result['median_ms'] = statistics.median(latency)
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def train():
    ART.mkdir(exist_ok=True)
    samples = corpus()
    groups = split(samples)
    parts = {k:partition(samples,v) for k,v in groups.items()}
    metadata = dict(seed=SEED,groups=groups,counts={k:len(v) for k,v in parts.items()},
                    bio_sha256=digest(DATA/'bio.jsonl'),validation={},chosen={})
    print(metadata['counts'])
    with tempfile.TemporaryDirectory() as temp:
        for name,params in [('CRF',{'c2':[0.01,0.1,0.5]}),('HMM',{'alpha':[0.001,0.01,0.1]})]:
            results = []
            for param,value in [(k,v) for k,vs in params.items() for v in vs]:
                path = Path(temp)/f'{name}_{value}'
                if name=='CRF':
                    model = CRF.fit(parts['train'],path,value)
                else:
                    model = HMM.fit(parts['train'],value)
                    model.save(path)
                metric = measure(model,parts['validation'])
                results.append({param:value,'f1':metric['micro']['f1'],'exact':metric['exact']})
                del model
            best = max(results,key=lambda r:(r['f1'],r['exact']))
            metadata['validation'][name] = results
            metadata['chosen'][name] = best
            print(name,best)
            dest = ART/('crf.model' if name=='CRF' else 'hmm.json')
            shutil.copyfile(Path(temp)/f'{name}_{best[param]}',dest)
    metadata['models'] = {f:digest(ART/f) for f in ['crf.model','hmm.json']}
    write(ART/'split.json',metadata)


def verify_fixture(sql):
    expected = {c:(a,p*1000,s,bool(v),sorted(keys.split()),AREAS[a][0],
                   [AMENITIES[k][0] for k in sorted(keys.split())]) for c,a,p,s,v,keys in FIXTURES}
    actual = {r['code']:tuple(r[k] for k in ['area','price','size','available','amenities','location','labels'])
              for r in db.search(sql)}
    if actual!=expected:
        raise ValueError('Dữ liệu đã khác seed. Hãy dùng schema thử riêng hoặc evaluate --demo. Không thay đổi dữ liệu đang dùng.')


def room_score(model,sql):
    rows = []
    for case in read(DATA/'cases.json'):
        c = extract(model,case['text'])['criteria']
        ready = 'area' in c and 'price' in c
        actual = [r['code'] for r in db.search(sql,c)] if ready else None
        rows.append(dict(**case,criteria=c,actual=actual,ok=actual==case['expected']))
    count = sum(r['ok'] for r in rows)
    return dict(correct=count,total=len(rows),accuracy=count/len(rows),cases=rows)


def evaluate(demo=False):
    meta = read(ART/'split.json')
    if digest(DATA/'bio.jsonl')!=meta['bio_sha256'] or any(digest(ART/f)!=h for f,h in meta['models'].items()):
        raise ValueError('Dữ liệu hoặc mô hình đã thay đổi. Hãy chạy train lại.')
    samples = partition(corpus(),meta['groups']['test'])
    report = dict(split=meta,backend='SQLite demo' if demo else 'MySQL',
                  system=platform.platform(),python=platform.python_version(),results={})
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)/'fixed.db' if demo else None
        if path:
            db.init_demo(path)
        with db.database(path) as sql:
            verify_fixture(sql)
            for name,model in load_models().items():
                result = measure(model,samples,timing=True)
                result['rooms'] = room_score(model,sql)
                print(name,result['micro'],result['exact'],result['median_ms'],result['rooms']['accuracy'])
                report['results'][name] = result
    write(ART/'report.json',report)


if __name__=='__main__':
    load_dotenv(db.ROOT/'.env')
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['train','evaluate'])
    parser.add_argument('--demo',action='store_true',help='Evaluate with a fresh SQLite fixture')
    args = parser.parse_args()
    if args.action=='train':
        train()
    else:
        evaluate(args.demo)
