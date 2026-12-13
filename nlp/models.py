import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from threading import Lock

import sklearn_crfsuite
import pycrfsuite

from .shared import symbol

ART = Path(__file__).resolve().parents[1]/'artifacts'


def features(words):
    seq = [symbol(w) for w in words]
    return [{'bias':1.0,'word':w,'digit':words[i][0].isdigit(),
             'unit':w in ('tr','trieu','vnd','dong','d'),
             'left':seq[i-1] if i else '<BOS>',
             'right':seq[i+1] if i+1<len(seq) else '<EOS>',
             'pair':(seq[i-1] if i else '^')+'|'+w}
            for i,w in enumerate(seq)]


class CRF:
    def __init__(self, path):
        self.path = str(path)
        self.lock = Lock()
        self.tagger = pycrfsuite.Tagger()
        self.tagger.open(self.path)

    @classmethod
    def fit(cls, samples, path, c2):
        estimator = sklearn_crfsuite.CRF(algorithm='lbfgs',c1=0.02,c2=c2,
                                         max_iterations=140,all_possible_transitions=True,
                                         model_filename=str(path))
        estimator.fit([features(x['tokens']) for x in samples],[x['tags'] for x in samples])
        return cls(path)

    def predict(self, words):
        if not words:
            return []
        with self.lock:
            return self.tagger.tag(features(words))


class HMM:
    """HMM bậc nhất. Xác suất log với làm trơn cộng trên các chuyển BIO hợp lệ."""
    def __init__(self, starts, transitions, emissions, vocab):
        self.starts = starts
        self.transitions = transitions
        self.emissions = emissions
        self.vocab = set(vocab)

    @classmethod
    def fit(cls,samples,alpha):
        initial, trans, emit = Counter(), defaultdict(Counter), defaultdict(Counter)
        vocab = set()
        for x in samples:
            tags = x['tags']
            initial[tags[0]] += 1
            for i,(word,tag) in enumerate(zip(x['tokens'],tags,strict=True)):
                obs = symbol(word)
                vocab.add(obs)
                emit[tag][obs] += 1
                if i:
                    trans[tags[i-1]][tag] += 1
        labels = sorted(emit)

        def probs(counts, alphabet):
            denominator = sum(counts.values()) + alpha*len(alphabet)
            return {k:math.log((counts[k]+alpha)/denominator) for k in alphabet}

        start = probs(initial,[y for y in labels if not y.startswith('I-')])
        transitions = {y:probs(trans[y],[z for z in labels
                        if not z.startswith('I-') or z[2:]==y[2:]]) for y in labels}
        emissions = {y:probs(emit[y],sorted(vocab)+['<UNK>']) for y in labels}
        return cls(start,transitions,emissions,vocab)

    def save(self,path):
        path.write_text(json.dumps({**vars(self),'vocab':sorted(self.vocab)},ensure_ascii=False),encoding='utf8')

    def predict(self,words):
        if not words:
            return []
        obs = [w if w in self.vocab else '<UNK>' for w in map(symbol,words)]
        scores = {y:p+self.emissions[y][obs[0]] for y,p in self.starts.items()}
        back = []
        for w in obs[1:]:
            next_scores, prev = {}, {}
            for y,row in self.emissions.items():
                best, prev[y] = max((v+self.transitions[z][y],z) for z,v in scores.items()
                                    if y in self.transitions[z])
                next_scores[y] = best+row[w]
            back.append(prev)
            scores = next_scores
        path = [max(scores,key=scores.get)]
        for mapping in reversed(back):
            path.append(mapping[path[-1]])
        return path[::-1]


def load_models():
    return {'CRF':CRF(ART/'crf.model'),
            'HMM':HMM(**json.loads((ART/'hmm.json').read_text(encoding='utf8')))}
