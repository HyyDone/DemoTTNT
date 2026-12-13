"""Tạo các câu mô phỏng từ mẫu đã đánh dấu, không lấy dữ liệu người thuê thực."""
import json
import re
import random
from pathlib import Path

from catalog import AREAS, AMENITIES
from nlp.shared import fold, tokenize

DATA = Path(__file__).resolve().parent/'data'
KINDS = dict(L='LOCATION',P='PRICE',A='AMENITY',B='AMENITY')
PRICES = ['dưới 4 triệu','tối đa 4 triệu','tối đa 4,5 triệu','4tr','4 triệu','4.000.000',
          '3 đến 5 triệu','từ 2 đến 4 triệu','3-4tr','từ 3tr đến 4tr','dưới 3tr',
          'không quá 5 triệu','tối đa 3.500.000','dưới 4.000.000 đồng','3,5tr','4.5 triệu',
          '2 – 3,5 triệu','5 triệu đồng','dưới 2 triệu','từ 4 triệu','tối đa 6tr',
          'ít hơn 5 triệu','3 triệu đến 4,5 triệu','4.000.000 VND','tối đa 3,5 triệu',
          'từ 2.000.000 đến 4.000.000','dưới 6 tr','4 triệu trở xuống','dưới 1 triệu',
          'tối thiểu 2 triệu','3 triệu - 5 triệu','từ 2,5 đến 3,5 triệu']


def annotate(pattern, values):
    text, entities = '', []
    for part in re.split(r'(\{[LPAB]\})',pattern,flags=re.I):
        if part.startswith('{'):
            key = part[1].upper()
            word = values[key]
            entities.append((len(text),len(text)+len(word),KINDS[key]))
            text += word
        else:
            text += part
    words, tags = [], []
    for t in tokenize(text):
        words.append(t['text'])
        tag = 'O'
        for a,b,kind in entities:
            if a<=t['start']<b:
                tag = ('B-' if t['start']==a else 'I-')+kind
        tags.append(tag)
    return dict(text=text,tokens=words,tags=tags)


def generate():
    rng = random.Random(372)
    seen = set()
    for i,pattern in enumerate((DATA/'patterns.txt').read_text(encoding='utf8').splitlines(),1):
        group = f'G{i:03}'
        for j in range(12):
            location = rng.choice(list(AREAS.values()))
            a,b = rng.sample(list(AMENITIES.values()),2)
            vals = dict(L=location[0] if j%2==0 else rng.choice(location[1:]),
                        A=rng.choice(a).lower(),B=rng.choice(b).lower(),P=rng.choice(PRICES))
            for k,transform in enumerate([str,fold]):
                sample = annotate(transform(pattern),{key:transform(v) for key,v in vals.items()})
                if sample['text'] in seen:
                    continue
                seen.add(sample['text'])
                yield dict(id=f'{group}-{j:02}-{k}',group=group,**sample)


if __name__=='__main__':
    rows = list(generate())
    with (DATA/'bio.jsonl').open('w',encoding='utf8') as f:
        for row in rows:
            print(json.dumps(row,ensure_ascii=False),file=f)
