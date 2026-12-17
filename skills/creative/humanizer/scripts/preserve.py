"""Local comparison of a proposed edit against its source. No truth or authorship verdict."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

WORD = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*")
BREAK = re.compile(r"(\r\n|\n|\r)")
NUMBER = re.compile(r"(?<!\w)[+−-]?[$€£¥]?\d+(?:[.,:/-]\d+)*(?:%|[A-Za-z]+)?")
PROTECTED = {
    "quantities": NUMBER,
    "dates": re.compile(r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
                        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|"
                        r"Dec(?:ember)?|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b"),
    "quoted wording": re.compile(r'''"[^"\n]+"|“[^”\n]+”|«[^»\n]+»|‘[^’\n]+’|(?<!\w)'[^'\n]+'(?!\w)'''),
    "references": re.compile(r"https?://[^\s)]+|\[[^\]\n]+\]|\([^()]*\b(?:19|20)\d\d[a-z]?\)|"
                             r"\b[\w.+-]+@[\w.-]+|@\w+|#\w+|`[^`\n]+`"),
    "polarity": re.compile(r"\b(?:no|never|not|neither|nor|none|without|cannot|hardly|"
                           r"nobody|nothing|unless)\b|n['’]t\b", re.I),
    "perspective": re.compile(r"\b(?:we|our|ours|I|my|mine|me|us)\b", re.I),
    "commitment": re.compile(r"\b(?:must|may|might|can|could|would|should|will|shall|likely|"
                             r"perhaps|possibly|probably|allegedly|reportedly|approximately|"
                             r"roughly|nearly|almost|only|all|each|every|some|always|if|until|"
                             r"at least|at most|before|after|fewer|more|less|up to|at most)\b", re.I),
    "controls": re.compile(r"[\x00-\x08\x0b-\x1f\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]"),
}
# Preserve speaker/topic order even when the same set of names survives.
NON_NAMES = set("""A An And As At After Before But By Can Could During For From He Her Here His
How However I If In It Its Just My No Now On One Our She So Some Since The Their Them Then There
These They This Those To Two We What When While With Without You Your That Today Moreover
Ultimately Furthermore Additionally Overall Although Despite Instead Most Many Not Yet Also""".split())
NAME = re.compile(r"\b[A-ZÀ-ÖØ-Þ][\w’'-]*\b")
SHAPE = re.compile(r"^\s*(?:[-+*>#|]|\d+[.)]\s|\w+\s*:)|[*_`\[\]<>|]|https?://|\S@\S")


def words(s):
    return WORD.findall(s)


def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def audit_facts(draft, notes, meaning):
    """Link every sentence to short, independently supplied records for review."""
    if draft.strip() == notes.strip():
        raise ValueError("use separate evidence, not a copy of the draft")

    def terms(s):
        return set(words(s.casefold()))

    records = [(n, s.strip(), terms(s)) for n, s in enumerate(notes.splitlines(), 1)
               if words(s)]
    if not records:
        raise ValueError("no evidence lines")
    checks = []
    for line, row in enumerate(draft.splitlines(), 1):
        for index, claim in enumerate(sentences(row), 1):
            if not claim:
                continue
            keys = terms(claim)
            # Word overlap retrieves candidate lines only. Never infer support from it.
            matches = []
            for n, excerpt, tokens in records:
                score = 2 * len(keys & tokens) / (len(keys) + len(tokens))
                if score >= 0.5:
                    matches.append((score, n, excerpt))
            matches.sort(key=lambda x: (-x[0], x[1]))
            reasons = []
            evidence = []
            close = min(0.70, matches[0][0] - 0.1) if matches else 0
            if not matches:
                reasons.append('no close evidence')
            elif len(matches) > 3 and matches[3][0] >= close:
                reasons.append('too many similar records')
            for score, number, excerpt in matches[:3]:
                check = line_report(excerpt, claim, meaning)
                evidence.append({'note_line': number, 'exact': excerpt == claim, **check})
                if check['flags'] and score >= close:
                    reasons.append('nearby evidence differs')
            if evidence and all(item['flags'] for item in evidence):
                reasons.append('no matching claim')
            checks.append({'line': line, 'sentence': index, 'flags': reasons,
                           'evidence': evidence})
    if not checks:
        raise ValueError('empty draft')
    return {'status': 'blocked' if any(c['flags'] for c in checks) else 'review',
            'checks': 'supplied notes only', 'draft_sha256': digest(draft),
            'notes_sha256': digest(notes), 'claims': checks}


def sentences(text):
    return re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Þ0-9"“])', text.strip())


def names(text):
    return [w for w in NAME.findall(text) if w not in NON_NAMES and len(w) > 1]


def features(text):
    values = {}
    for key, pattern in PROTECTED.items():
        seq = [m.group() for m in pattern.finditer(text)]
        values[key] = [v.lower() for v in seq] if key in ("polarity", "commitment", "perspective") else seq
    values['names'] = names(text)
    # The same numbers in the same order can now describe different things.
    units = []
    for number in NUMBER.finditer(text):
        following = re.match(r"\s+([A-Za-zÀ-ÿ-]+)", text[number.end():])
        if following:
            units.append((number.group(), following[1].casefold()))
    values['number associations'] = units
    return values


def fixed_line(s, generating=True):
    return (not s.strip() or s != s.strip() or SHAPE.search(s) or s.isupper()
            or re.match(r'^(INT\.|EXT\.|INT/EXT\.|CUT TO:|FADE )', s)
            or PROTECTED['controls'].search(s) or PROTECTED['references'].search(s)
            or (generating and PROTECTED['quoted wording'].search(s)))


def fixed_rows(rows, generating=True):
    """Keep whole code fences, including blank lines and content."""
    fence = None
    result = set()
    for i, s in enumerate(rows):
        start = re.match(r'^\s*(`{3,}|~{3,})', s)
        if fence or start or fixed_line(s, generating):
            result.add(i)
        if start and not fence:
            fence = start[1]
        elif fence and re.fullmatch(r'\s*' + fence[0] + '{' + str(len(fence)) + r',}\s*', s):
            fence = None
    return result


class Meaning:
    """NLI in both directions on aligned English sentences, never silently truncate."""

    def __init__(self, runtime: Path):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np
        self.tok = Tokenizer.from_file(str(runtime / 'tokenizer.json'))
        self.tok.no_truncation()
        self.tok.no_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        self.net = ort.InferenceSession(str(runtime / 'model.onnx'), options,
                                        providers=['CPUExecutionProvider'])

    def score(self, left, right):
        pair = self.tok.encode(left, right)
        if len(pair.ids) > 512:
            return None
        data = {'input_ids': self.np.array([pair.ids], dtype='int64'),
                'attention_mask': self.np.array([pair.attention_mask], dtype='int64')}
        logits = self.net.run(None, data)[0][0]
        probs = self.np.exp(logits - logits.max())
        # cross-encoder/nli-deberta-v3-small config, 0 contradiction, 1 entailment, 2 neutral
        return round(float(probs[1] / probs.sum()), 5)

    def tokens(self, text):
        return len(self.tok.encode(text, add_special_tokens=False).ids)


def reversed_cause(a, b):
    """Catch an exchanged cause and effect even when NLI sees the same words."""
    def sides(t):
        chunks = re.split(r"\b(?:because|due to the fact that|as a result of)\b", t.lower())
        if len(chunks) != 2:
            return None
        return [set(words(c)) - {"the","a","an","is","of","was","it","for","and"} for c in chunks]
    x, y = sides(a), sides(b)
    if not (x and y):
        return False
    return (len(x[0]&y[1]) > len(x[0]&y[0]) and len(x[1]&y[0]) > len(x[1]&y[1]))


def line_report(left, right, meaning, protect=()):
    flags = []
    scores = []
    if left == right:
        return {'flags': [], 'entailment': []}
    if not left.strip() or not right.strip():
        return {'flags': ['empty or inserted line'], 'entailment': []}
    for term in protect:
        if left.count(term) != right.count(term):
            flags.append('protected wording')
    a, b = sentences(left), sentences(right)
    if len(a) != len(b):
        flags.append('sentence alignment')
    for idx, (x, y) in enumerate(zip(a, b), 1):
        if x == y:
            continue
        if x[-1:] in '.!?' and x[-1:] != y[-1:]:
            flags.append('sentence force')
        old = features(x)
        new = features(y)
        flags.extend(k for k in old if old[k] != new[k])
        if reversed_cause(x, y):
            flags.append('cause and effect')
        if meaning:
            pair = [meaning.score(x, y), meaning.score(y, x)]
            scores.append({'sentence': idx, 'forward': pair[0], 'reverse': pair[1]})
            if None in pair:
                flags.append('context limit')
            elif min(pair) < 0.85:
                flags.append('meaning needs review')
    return {'flags': sorted(set(flags)), 'entailment': scores}


def verify(source, edit, meaning, protect=(), strict=False, keep=()):
    left, right = BREAK.split(source), BREAK.split(edit)
    original, revised = left[::2], right[::2]
    if any((not s or s not in source) for s in protect):
        raise ValueError('protected wording missing from source')
    if any(i < 1 or i > len(original) for i in keep):
        raise ValueError('protected line outside source')
    issues, checked = [], []
    if strict:
        size = meaning.tokens if meaning else lambda s: len(words(s))
        if abs(size(source) - size(edit)) > 0.1 * max(1, size(source)):
            issues.append('length')
    if left[1::2] != right[1::2]:
        issues.append('line count or breaks')
    locked = fixed_rows(original, generating=False)
    for i, (a, b) in enumerate(zip(original, revised), 1):
        if a == b:
            continue
        row = line_report(a, b, meaning, protect)
        if i in keep or i-1 in locked:
            row['flags'].append('protected line')
        if SHAPE.search(b) and not SHAPE.search(a):
            row['flags'].append('new markup or role label')
        issues.extend(row['flags'])
        checked.append({'line': i, **row})
    return {'status': 'blocked' if issues else ('unchanged' if edit == source else 'review'),
            'checks': 'rules+nli' if meaning else 'rules only', 'flags': sorted(set(issues)),
            'lines': checked, 'source_sha256': digest(source), 'edit_sha256': digest(edit)}


def style(text):
    parts = [s for l in text.splitlines() for s in sentences(l) if words(s)]
    count = sum(len(words(s)) for s in parts)
    if not count:
        raise ValueError('no words in sample')
    return [count/len(parts), sum(s.count(',') for s in parts)/len(parts),
            len(re.findall(r"\w['’]\w", text))/count, text.count('?')/len(parts)]


def distance(a, b):
    return sum(abs(x-y)*weight for x,y,weight in zip(a, b, (0.04, 0.3, 3, 0.5)))


def novel_overlap(source, candidate, voice):
    def grams(s):
        tokens = [w.casefold() for w in words(s)]
        return set(zip(*(tokens[i:] for i in range(6))))
    return bool((grams(candidate) - grams(source)) & grams(voice))
