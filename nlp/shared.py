import re
import unicodedata
from decimal import Decimal

from catalog import AREAS, AMENITIES

TYPES = ('LOCATION','PRICE','AMENITY')
TOKEN = re.compile(r'\d{1,3}(?:[.,]\d{3}){2,}|\d+(?:[.,]\d+)?|[^\W\d_]+(?:[\u0300-\u036f][^\W\d_]*)*|[^\s]', re.UNICODE)


def fold(s):
    s = unicodedata.normalize('NFD', s.lower().replace('đ','d'))
    return ''.join(c for c in s if not unicodedata.combining(c))


def tokenize(text):
    return [dict(text=m[0], start=m.start(), end=m.end()) for m in TOKEN.finditer(text)]


def symbol(word):
    if word[0].isdigit():
        return '<MONEY>' if len(word) >= 6 else '<NUM>'
    return fold(word)


def merge(text, tokens, tags):
    """I không có tiền tố hợp lệ mở cụm mới. Khoảng ký tự [start,end)."""
    spans = []
    prev = None
    for token, tag in zip(tokens, tags, strict=True):
        if tag == 'O':
            prev = None
            continue
        prefix, kind = tag.split('-')
        if prefix == 'I' and kind == prev:
            spans[-1]['end'] = token['end']
        else:
            spans.append(dict(type=kind,start=token['start'],end=token['end']))
        prev = kind
    for s in spans:
        s['text'] = text[s['start']:s['end']]
    return spans


def amount(raw):
    if re.fullmatch(r'\d{1,3}(?:[.,]\d{3}){2,}',raw):
        return int(re.sub(r'[.,]','',raw))
    value = Decimal(raw.replace(',','.'))
    return int(value * (1_000_000 if value < 1000 else 1))


def budget(phrase):
    s = fold(phrase)
    nums = [amount(t['text']) for t in tokenize(s) if t['text'][0].isdigit()]
    if not nums or any(n < 1 or n > 2_000_000_000 for n in nums):
        return None
    if len(nums)==2 and nums[0]<=nums[1]:
        return {'min': nums[0], 'max': nums[1]}
    if len(nums)!=1:
        return None
    if re.search(r'\b(tu|tro len|toi thieu)\b',s):
        return {'min': nums[0]}
    return {'max': nums[0], 'exclusive': bool(re.search(r'\b(duoi|it hon|thap hon)\b|<(?![=])',s))}


def canonical(s):
    return re.sub(r'[\s.\-]','',fold(s))


ALIASES = {kind: {canonical(alias): code for code, names in items.items() for alias in names}
           for kind,items in [('LOCATION',AREAS),('AMENITY',AMENITIES)]}


def normalize(spans):
    data = {}
    for span in spans:
        kind, text = span['type'], span['text']
        if kind=='PRICE':
            price = budget(text)
            if price:
                data['price'] = price
            continue
        code = ALIASES[kind].get(canonical(text))
        if code and kind=='LOCATION':
            data['area'] = code
        elif code:
            keys = data.setdefault('amenities',[])
            if code not in keys:
                keys.append(code)
    return data


def extract(model, text):
    tokens = tokenize(text)
    tags = model.predict([t['text'] for t in tokens])
    spans = merge(text,tokens,tags)
    return dict(spans=spans,criteria=normalize(spans))


def revise(previous, delta, text):
    state = {**previous, **delta}
    keys = list(previous.get('amenities',[]))
    added = delta.get('amenities',[])
    if re.search(r'\b(bo|khong can|xoa|khong yeu cau)\b',fold(text)):
        keys = [k for k in keys if k not in added] if added else (
            [] if 'tien ich' in fold(text) else keys)
    else:
        keys.extend(k for k in added if k not in keys)
    state['amenities'] = keys
    return state
