"""Read one reviewed, user-local English library. No fetching or learning from drafts."""
from __future__ import annotations

import json
import re
from statistics import mean

from preserve import digest, sentences, style, words

# The only additions allowed in generation prompts. Never interpolate catalog or article text.
CUES = {
    'action': 'Keep the existing visual beats, shot order, framing and pauses. Prefer visible '
              'action to explanation. Do not add shots or actions.',
    'dialogue': 'Edit only this speaker’s words. Keep their register, repetitions, fragments '
                'and interruptions. Never add dialogue, speaker cues or stage business.',
    'narration': 'Keep the narrator’s distance, time and dry observations. Leave the joke '
                 'implicit. Do not add commentary or character knowledge.',
    'treatment': 'Track the existing physical action and how one event leads to the next. '
                 'Preserve tense, repeated images and reported speech. Do not invent beats.',
    'essay': 'Use plain, direct language about the decision and its practical consequences. '
             'Preserve any qualification, aside or short judgment already there.',
    'dispatch': 'Keep the sequence of observations, the specific work people did and any direct '
                'thanks. Let short reactions stay short.',
    'newsletter': 'Write person to person. Keep the news and any existing invitation clear. '
                  'Do not add a greeting, sign-off, enthusiasm or call to action.',
}


def grams(text):
    tokens = [w.casefold().replace('’', "'") for w in words(text)]
    return set(zip(*(tokens[i:] for i in range(6))))


def band(sentence):
    size = len(words(sentence))
    return 0 if size <= 6 else 2 if size >= 25 else 1


def average(rows):
    return [mean(column) for column in zip(*rows)]


def _file(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('missing or linked writing library file')
    return path.read_bytes().decode('utf-8')


# Observations about which engine was chosen are deliberately separate from
# tentative editorial cues. Only these fixed phrases can enter a prompt.
SUGGESTIONS = {
    'natural_contractions': 'Use contractions where they suit the speaker and the register.',
    'practical_detail': 'Give practical details room, especially what someone actually had to do.',
    'plain_observation': 'Get straight to what we see or hear. Use everyday words for the observation.',
}


def apply_preferences(root, author, profile):
    path = root / 'reading-preferences.json'
    if not path.exists() and not path.is_symlink():
        return
    raw = _file(path)
    data = json.loads(raw)
    if data['version'] != 1 or data['owner_sha256'] != digest(author):
        raise ValueError('writing preferences do not match the library')
    keys = data['suggestions'].get(profile.summary['name'], [])
    if not isinstance(keys, list) or len(keys) > len(SUGGESTIONS):
        raise ValueError('invalid writing preferences')
    hints = [SUGGESTIONS[key] for key in dict.fromkeys(keys)]
    if hints:
        profile.cue += ' ' + ' '.join(hints)
        profile.guide['tentative_preferences'] = hints
        profile.summary['preferences_sha256'] = digest(raw)


def load(root, name=None, source=''):
    if root.is_symlink() or (root / 'texts').is_symlink():
        raise ValueError('linked writing library')
    raw = _file(root / 'catalog.json')
    catalog = json.loads(raw)
    try:
        if (catalog['version'] != 1 or catalog['language'] != 'en'
                or not isinstance(catalog['author'], str) or not catalog['author'].strip()
                or not isinstance(catalog['profiles'], dict) or not catalog['profiles']
                or not isinstance(catalog['documents'], list)):
            raise ValueError('invalid writing catalog')
        profiles = catalog['profiles']
        if name is not None and name not in profiles:
            raise ValueError('unknown writing profile')
        groups = {}
        for key, info in profiles.items():
            if (key not in CUES or not isinstance(info['use'], str)
                    or not isinstance(info['guidance'], list) or not info['guidance']
                    or not all(isinstance(s, str) for s in info['guidance'])):
                raise ValueError('invalid writing profile')
            groups[key] = []
        ids, bodies, protected = set(), set(), set()
        draft = ' '.join(source.casefold().split())
        for doc in catalog['documents']:
            key = doc['id']
            if doc['origin'] == 'published':
                if not doc['url'].startswith('https://'):
                    raise ValueError('missing public source')
            elif doc['origin'] == 'supplied':
                if not re.fullmatch(r'[0-9a-f]{64}', doc['source_sha256']):
                    raise ValueError('missing supplied source fingerprint')
            else:
                raise ValueError('unreviewed source origin')
            if (not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,95}', key) or key in ids
                    or doc['author'] != catalog['author'] or doc['profile'] not in groups):
                raise ValueError('invalid or duplicate writing source')
            text = _file(root / 'texts' / (key + '.txt'))
            canonical = ' '.join(text.casefold().split())
            if (digest(text) != doc['sha256'] or canonical in bodies or len(words(text)) < 20):
                raise ValueError('changed, duplicate or short writing source')
            ids.add(key)
            bodies.add(canonical)
            # Copy protection spans the collection, never a join between two extracts.
            for line in text.splitlines():
                protected.update(grams(line))
            if not draft or (draft != canonical and not (
                    len(words(draft)) >= 20 and (draft in canonical or canonical in draft))):
                groups[doc['profile']].append(text)
        if name is not None and not groups[name]:
            raise ValueError('no independent writing samples for this profile')
        if name is None:
            if not all(groups.values()):
                raise ValueError('empty writing profile')
            return {'author': catalog['author'], 'language': 'en',
                    'profiles': {k: {'use': profiles[k]['use'], 'documents': len(g)}
                                 for k, g in groups.items()}}
        profile = Profile(name, groups[name], protected, profiles[name], digest(raw))
        apply_preferences(root, catalog['author'], profile)
        return profile
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError('invalid writing catalog') from exc


class Profile:
    def __init__(self, name, texts, protected, info, fingerprint):
        self.protected = protected
        self.cue = CUES[name]
        self.summary = {'name': name, 'documents': len(texts), 'catalog_sha256': fingerprint}
        self.guide = {**self.summary, 'use': info['use'], 'guidance': info['guidance'],
                      'words': sum(len(words(t)) for t in texts)}
        # Give each article one vote within a length band. A long article should
        # not dominate, nor should short asides compete with a whole explanation.
        sections = [[], [], []]
        for text in texts:
            bins = [[], [], []]
            for line in text.splitlines():
                for s in sentences(line):
                    if words(s):
                        bins[band(s)].append(s)
            for group, items in zip(sections, bins):
                if items:
                    group.append(style('\n'.join(items)))
        fallback = average([style(t) for t in texts])
        self.targets = [average(items) if items else fallback for items in sections]

    def target(self, sentence):
        return self.targets[band(sentence)]

    def overlaps(self, original, edit):
        return bool((grams(edit) - grams(original)) & self.protected)
