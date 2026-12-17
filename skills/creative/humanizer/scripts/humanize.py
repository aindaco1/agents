#!/usr/bin/env python3
"""Draft or compare UTF-8 prose locally. Nothing is published or overwritten."""
from __future__ import annotations

import argparse
import difflib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import writing_library
from preserve import (BREAK, Meaning, audit_facts, digest, distance, fixed_rows, line_report, novel_overlap,
                      sentences, style, verify, words)

HOME = Path.home() / '.local/share/dustwave/humanizer/1'
MODEL = 'Qwen3-4B-Base.Q8_0.gguf'
ADAPTER = 'hip-qwen3-4b-base-q8_0.gguf'
SMAUG = 'Smaug-Humanizer-Q8_0.gguf'
MLX_MODEL = 'Qwen3.5-4B-6bit'
EXE = 'llama-b13375/llama-completion'
OPEN = re.compile(r'^(?:It is (?:also )?(?:important|worth) (?:noting|to note) that |'
                  r'It should be (?:noted|mentioned|pointed out) that |'
                  r'(?:Furthermore|Moreover|Additionally|In conclusion|All in all|Ultimately), )')
CUTS = (
    ('in order to', 'to'), ('due to the fact that', 'because'),
    ('in the event that', 'if'), ('for the purpose of', 'for'),
    ('at this point in time', 'now'), ('in the near future', 'soon'),
    ('a significant amount of time', 'a long time'), ('in close proximity to', 'near'),
    ('serves as a reminder of', 'recalls'), ('in a manner that', 'in a way that'),
    ('on a daily basis', 'daily'), ('prior to', 'before'), ('in spite of the fact that', 'although'),
    ('has the ability to', 'can'), ('a wide range of different', 'different'),
    ('plays a crucial role in the way', 'shapes how'),
    ('I wanted to take a moment to thank you for taking the time to come', 'Thank you for coming'),
)
SIGNAL = re.compile(r'\b(?:underscores?|delve|showcases?|pivotal|testament|multifaceted|'
                    r'very important|plays a (?:key|crucial|vital) role|the fact that|a (?:wide (?:array|range)|variety) of)\b', re.I)


def read(path):
    return Path(path).read_bytes().decode('utf-8')


def tighten(s):
    upper = s[:1].isupper()
    s = OPEN.sub('', s)
    for old, new in CUTS:
        s = re.sub(r'\b' + old + r'\b', new, s, flags=re.I)
    return s[:1].upper() + s[1:] if upper and s else s


def clutter(s):
    return sum(bool(OPEN.match(x)) for x in sentences(s)) + max(
        len(SIGNAL.findall(s)), sum(s.lower().count(old) for old, _ in CUTS))


def rewrite_prompt(text, cue='', full=False):
    if full:
        return ('Rewrite the entire passage in the writer’s voice. ' + cue + '\n'
                'Recast every sentence. You may combine or split sentences and change paragraph '
                'structure. Preserve every fact, role, event, timing, condition, point of view and '
                'degree of certainty. Do not invent anything. Return only the prose in paragraphs.'
                '\n\nText:\n' + text.strip())
    instructions = ('Edit this passage in the writer’s voice. Cut unnecessary framing. ' + cue + ' Keep who did what, every condition and the degree of certainty. '
                    'Do not invent specifics.' if cue else
                    'Rewrite the AI-written text below in a natural human voice, with your own wording and rhythm.')
    return (instructions + '\n\n'
            'Preserve every fact, number, name and quotation. Keep the language, structure and '
            'sentence count. Return only the rewritten text.\n\n'
            'Text:\n' + text.strip())


def mlx_drafts(jobs, seed, count, cue='', full=False):
    """Use one isolated process per document. No voice sample or locked rows cross the pipe."""
    if not jobs:
        return {}
    python = HOME / 'mlx/bin/python'
    model = HOME / MLX_MODEL
    if not python.is_file() or not (model / 'model.safetensors').is_file():
        raise RuntimeError('local Qwen3.5 MLX environment or weights missing, see references/local-rewriting.md')
    requests = [[seed + i*4 + draw, min(900, 4*len(words(text))+80), rewrite_prompt(text, cue, full)]
                for i, text in jobs.items() for draw in range(count)]
    env = {k: v for k, v in os.environ.items() if k in ('PATH', 'TMPDIR', 'HOME', 'LANG')}
    env.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', TOKENIZERS_PARALLELISM='false')
    worker = Path(__file__).resolve().with_name('mlx_rewrite.py')
    command = [str(python), '-IB', str(worker), str(model)]
    if full:
        command.append('--paragraphs')
    run = subprocess.run(command,
                         input=json.dumps(requests), encoding='utf-8', capture_output=True,
                         cwd=HOME, env=env, timeout=150*len(requests))
    if run.returncode:
        raise RuntimeError(f'Qwen3.5 MLX inference failed, exit {run.returncode}. Check the isolated runtime.')
    try:
        answers = json.loads(run.stdout)
    except json.JSONDecodeError:
        raise RuntimeError('invalid MLX response') from None
    if (not isinstance(answers, list) or len(answers) != len(requests)
            or any(not isinstance(s, str) for s in answers)):
        raise RuntimeError('incomplete MLX response')
    return {i: answers[j*count:(j+1)*count] for j, i in enumerate(jobs)}


def candidates(text, seed, count, engine, cue='', full=False):
    """Each draw starts from the original. Keep data out of process arguments."""
    if engine == 'smaug':
        # Smaug uses literal turn delimiters. llama-completion adds the BOS token.
        body = '<start_of_turn>user\n' + rewrite_prompt(text, cue, full) + '<end_of_turn>\n<start_of_turn>model\n'
        stop = '<end_of_turn>'
        weights = ['-m', str(HOME/SMAUG)]
    elif engine == 'hip':
        body = '<source_text>\n' + text + '\n</source_text>\n\n<target_text>\n'
        stop = '</target_text>'
        weights = ['-m', str(HOME/MODEL), '--lora', str(HOME/ADAPTER)]
    else:
        raise ValueError('unknown generation engine')
    with tempfile.TemporaryDirectory(prefix='dw-edit-') as folder:
        prompt = Path(folder) / 'input.txt'
        prompt.write_text(body, encoding='utf-8')
        for attempt in range(count):
            sampling = (['--temp', '1.0', '--top-p', '0.95', '--top-k', '64', '--min-p', '0']
                        if engine == 'smaug' else
                        ['--temp', str(0.55 + 0.15*attempt), '--top-p', '0.92'])
            cmd = [str(HOME/EXE), '--offline', *weights,
                   '-c', '2048', '-n', str(min(900, 4*len(words(text))+80)),
                   '--seed', str(seed+attempt), *sampling,
                   '--no-warmup', '--no-conversation', '--no-display-prompt',
                   '--no-escape', '-r', stop, '-f', str(prompt)]
            env = {k: v for k, v in os.environ.items() if k in ('PATH','TMPDIR','HOME','LANG')}
            run = subprocess.run(cmd, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True,
                                 env=env, timeout=150, encoding='utf-8')
            if run.returncode:
                raise RuntimeError(f'{engine} local inference failed, exit {run.returncode}')
            result, end, _ = run.stdout.partition(stop)
            if not end and not result.strip():
                raise RuntimeError('the local model returned no output')
            yield (result.strip() if full else ' '.join(result.split())) if end else ''


def rank(original, candidate, target, entail):
    # Soft preferences only. No reference prose or detector output enters the prompt.
    saved = (len(words(original)) - len(words(candidate))) / max(len(words(original)), 1)
    gain = 1.5 * (clutter(original) - clutter(candidate)) + 1.3 * saved
    if target:
        gain += distance(style(original), target) - distance(style(candidate), target)
    # Favour the smallest edit when both remove the same scaffolding.
    change = 1 - difflib.SequenceMatcher(None, original, candidate, autojunk=False).ratio()
    return gain - (1 - entail) * 0.45 - 1.6 * change


def overlaps(voice, original, edit):
    if isinstance(voice, writing_library.Profile):
        return voice.overlaps(original, edit)
    return bool(voice and novel_overlap(original, edit, voice))


def choose(text, draws, meaning, args, voice, target):
    trials = []
    winner, best, origin = text, 0.0, 'source'
    seen = {text}
    for method, alt in draws:
        if not alt:
            trials.append({'method': method, 'flags': ['unaligned or incomplete']})
            continue
        if alt in seen:
            trials.append({'method': method, 'flags': ['duplicate']})
            continue
        seen.add(alt)
        check = line_report(text, alt, meaning, args.protect)
        flags = check['flags']
        if not words(alt) or alt[-1:] != text[-1:]:
            flags.append('incomplete')
        if method != 'trim' and not 0.55 <= len(words(alt))/max(1, len(words(text))) <= 1.20:
            flags.append('length')
        if overlaps(voice, text, alt):
            flags.append('voice sample overlap')
        if alt and fixed_rows([alt]):
            flags.append('markup')
        entry = {'method': method, 'flags': flags}
        if method != 'trim' and clutter(alt) >= clutter(text) and clutter(text):
            flags.append('no reduction in filler')
        if method != 'trim' and SIGNAL.search(alt) and not SIGNAL.search(text):
            flags.append('added filler')
        if not flags:
            scores = [v[k] for v in check['entailment'] for k in ('forward','reverse')]
            score = rank(text, alt, target, min(scores, default=1.0))
            entry['gain'] = round(score, 4)
            if score > best:
                origin, winner, best = method, alt, score
        trials.append(entry)
    return winner, {'choice': origin, 'trials': trials}


def rewrite(source, meaning, args, voice='', profile=None):
    if voice and (len(words(voice)) < 20 or voice.strip() == source.strip()):
        raise ValueError('supply a separate approved voice sample of at least 20 words')
    target = style(voice) if voice else None
    options = {}
    if args.profile is not None:
        if profile is None:
            profile = writing_library.load(HOME.parent / 'writing-library', args.profile, source)
        voice = profile
        options['cue'] = profile.cue
    parts = BREAK.split(source)
    rows = parts[::2]
    locked = fixed_rows(rows)
    if any(i < 1 or i > len(rows) for i in args.only + args.keep):
        raise ValueError('selected line outside source')
    if set(args.only) & set(args.keep):
        raise ValueError('a line cannot be both selected and protected')
    if any(not term or term not in source for term in args.protect):
        raise ValueError('protected wording missing from source')
    engine = 'mlx' if args.engine == 'auto' else args.engine
    skipped, jobs = {}, {}
    for i, text in enumerate(rows):
        if not text.strip():
            continue
        n = i+1
        if i in locked or n in args.keep or (args.only and n not in args.only):
            skipped[i] = 'protected'
        elif len(words(text)) > 250 or len(text) > 1800 or not text.endswith(('.', '?', '!')):
            skipped[i] = 'manual'
        elif engine != 'trim' and (args.engine != 'auto' or args.only or clutter(text)):
            if meaning.tokens(text) > 850:
                raise ValueError('selected passage exceeds the local context limit')
            jobs[i] = text

    drafts = mlx_drafts(jobs, args.seed, args.draws, **options) if engine == 'mlx' else {}
    details = []
    for i, text in enumerate(rows):
        if not text.strip():
            continue
        n = i+1
        if i in skipped:
            details.append({'line': n, 'choice': skipped[i]})
            continue
        original = sentences(text)
        pool = [[] for _ in original]
        if args.engine in ('auto', 'trim'):
            for j, item in enumerate(original):
                if item[:1].isupper():
                    pool[j].append(('trim', tighten(item)))
        if i in jobs:
            results = drafts[i] if engine == 'mlx' else candidates(text, args.seed+i*4, args.draws, engine, **options)
            for j, result in enumerate(results):
                split = sentences(result)
                aligned = len(split) == len(original)
                for pos, draws in enumerate(pool):
                    draws.append((f'{engine}-{j+1}', split[pos] if aligned else ''))
        pieces, choices = [], []
        cursor = 0
        for j, (item, draws) in enumerate(zip(original, pool)):
            start = text.index(item, cursor)
            # Compare each sentence in both directions. If the structure changed,
            # reject the entire draw rather than guessing at correspondence.
            if profile:
                target = profile.target(item)
            value, info = choose(item, draws, meaning, args, voice, target)
            pieces.extend((text[cursor:start], value))
            cursor = start + len(item)
            choices.append({'sentence': j+1, **info})
        result = ''.join(pieces) + text[cursor:]
        flags = line_report(text, result, meaning, args.protect)['flags']
        if overlaps(voice, text, result):
            flags.append('voice sample overlap')
        if flags:
            result = text
        parts[2*i] = result
        selected = 'source' if text == result else 'draft'
        details.append({'line': n, 'choice': selected, 'sentences': choices,
                        'reverted_for': flags})
    edit = ''.join(parts)
    report = verify(source, edit, meaning, args.protect, args.strict, args.keep)
    if profile and profile.overlaps(source, edit):
        report['flags'].append('voice sample overlap')
    if report['flags']:
        # A cross-sentence or whole-document invariant failed. Never emit a partial edit.
        problems = report['flags']
        edit = source
        report = verify(source, source, meaning, args.protect, args.strict, args.keep)
        report['reverted_document_for'] = problems
    report['selection'] = details
    report['engine'] = args.engine
    report['generator'] = engine if jobs else None
    report['voice_sample_used'] = bool(voice)
    if profile:
        report['profile'] = profile.summary
    return edit, report


def compare(source, result, model, args, profile=None):
    report = verify(source, result, model, args.protect, args.strict, args.keep)
    if model and {'line count or breaks', 'sentence alignment'}.intersection(report['flags']):
        # Unaligned rows still block delivery. Show a second view across the whole
        # passage, including any rows that could not be paired. Never truncate.
        report['passage_entailment'] = {'forward': model.score(source, result),
                                        'reverse': model.score(result, source)}
    if profile:
        report['profile'] = profile.summary
    if overlaps(profile, source, result):
        report['flags'].append('voice sample overlap')
        report['status'] = 'blocked'
    return report


def paired_drafts(source, model, args):
    """Write review material only after both offline engines finish on the same inputs."""
    library = HOME.parent / 'writing-library'
    dest = args.out_dir
    if dest.exists() or dest.is_symlink() or dest.resolve().is_relative_to(library.resolve()):
        raise ValueError('choose a fresh comparison directory outside the writing library')
    if model is None:
        raise ValueError('paired drafts require semantic verification')
    profile = writing_library.load(library, args.profile, source) if args.profile is not None else None
    voice = read(args.voice) if args.voice else ''
    if args.voice and (len(words(voice)) < 20 or voice.strip() == source.strip()):
        raise ValueError('supply a separate approved voice sample of at least 20 words')
    if args.notes and args.notes.resolve().is_relative_to(library.resolve()):
        raise ValueError('supply independent evidence outside the writing library')
    notes = read(args.notes) if args.notes else None
    if notes is not None and notes.strip() in ('', source.strip(), voice.strip()):
        raise ValueError('supply separate evidence for the comparison')
    if args.full:
        rows = source.splitlines()
        if (args.only or args.keep or args.protect or args.voice
                or any(rows[i].strip() for i in fixed_rows(rows))):
            raise ValueError('use line editing for protected text, selections or one-off samples')
        if len(words(source)) > 250 or model.tokens(source) > 850:
            raise ValueError('use a shorter self-contained passage for a full comparison')
    drafts = []
    for engine in ('mlx', 'smaug'):
        if args.full:
            cue = profile.cue if profile else ''
            if engine == 'mlx':
                text = mlx_drafts({0: source}, args.seed, 1, cue, full=True)[0][0]
            else:
                text = next(candidates(source, args.seed, 1, engine, cue, full=True), '')
            if not text.strip():
                raise RuntimeError(f'{engine} returned an incomplete draft')
            # The engines strip surrounding whitespace, including final newlines.
            text = source[:len(source) - len(source.lstrip())] + text.strip() + source[len(source.rstrip()):]
            report = compare(source, text, model, args, profile)
        else:
            options = argparse.Namespace(**vars(args), engine=engine, draws=1)
            text, report = rewrite(source, model, options, voice, profile)
        if notes is not None:
            report['evidence'] = audit_facts(text, notes, model)
        if args.diff:
            report['diff'] = list(difflib.unified_diff(source.splitlines(), text.splitlines(),
                                                       'source', 'revision', lineterm=''))
        drafts.append((text, dict(report, engine=engine)))
    if (read(args.source) != source or (args.notes and read(args.notes) != notes)
            or (args.voice and read(args.voice) != voice)
            or (profile and writing_library.load(library, args.profile, source).summary != profile.summary)):
        raise ValueError('comparison inputs changed during editing')
    if secrets.randbelow(2):
        drafts.reverse()
    blocked = any(r['status'] == 'blocked' or r.get('evidence', {}).get('status') == 'blocked'
                  for _, r in drafts)
    summary = {'status': 'blocked' if blocked else 'review', 'full': args.full,
               'distinct': drafts[0][0].strip() != drafts[1][0].strip(),
               'evidence_checked': notes is not None}
    key = dict(summary, source_sha256=digest(source), seed=args.seed,
               versions={label: r for label, (_, r) in zip('AB', drafts)})
    # A failed generation cannot leave a half-pair. Never overwrite an existing run.
    dest.mkdir(mode=0o700)
    for name, body in [('A.txt', drafts[0][0]), ('B.txt', drafts[1][0]),
                       ('key.json', json.dumps(key, ensure_ascii=False, indent=2) + '\n')]:
        with os.fdopen(os.open(dest / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as out:
            out.write(body.encode('utf-8'))
    return summary


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    browse = sub.add_parser('profiles', help='inspect reviewed local styles without printing passages')
    browse.add_argument('name', nargs='?')
    check = sub.add_parser('check', help='compare a proposed edit with its original')
    facts = sub.add_parser('facts', help='compare every draft sentence to independent notes')
    facts.add_argument('source', type=Path, help='draft to audit')
    facts.add_argument('notes', type=Path, help='one sourced statement per line')
    write = sub.add_parser('rewrite', help='create a new draft from the supplied source')
    pair = sub.add_parser('pair', help='prepare private MLX and Smaug alternatives for review')
    pair.add_argument('--out-dir', type=Path, required=True, help='new private comparison directory')
    pair.add_argument('--notes', type=Path, help='independent evidence for both alternatives')
    pair.add_argument('--full', action='store_true', help='recompose complete plain prose for manual review')
    for cmd in (check, write, pair):
        cmd.add_argument('source', type=Path)
        cmd.add_argument('--protect', action='append', default=[], metavar='EXACT_TEXT')
        cmd.add_argument('--keep', type=int, action='append', default=[], metavar='LINE')
        cmd.add_argument('--strict', action='store_true', help='also limit document token drift to 10 percent')
        cmd.add_argument('--diff', action='store_true', help='include a unified diff in JSON')
    check.add_argument('revision', type=Path)
    check.add_argument('--rules-only', action='store_true', help='skip semantic checks explicitly')
    write.add_argument('--out', type=Path, required=True, help='new UTF-8 file')
    for cmd in (write, pair):
        cmd.add_argument('--only', type=int, action='append', default=[], metavar='LINE')
        cmd.add_argument('--seed', type=int, default=17)
        reference = cmd.add_mutually_exclusive_group()
        reference.add_argument('--voice', type=Path)
        reference.add_argument('--profile', help='use a local style listed by profiles')
    check.add_argument('--profile', help='guard against copied phrases in the local library')
    write.add_argument('--draws', type=int, choices=(1,2,3), default=1)
    write.add_argument('--engine', choices=('mlx','auto','trim','hip','smaug'), default='mlx',
                       help='default mlx uses Qwen3.5 4B. auto uses trim and selective MLX. '
                            'hip and smaug retain Qwen3 HIP and Smaug 12B. All modes verify edits.')
    return p


def main():
    args = parser().parse_args()
    library = HOME.parent / 'writing-library'
    if args.action == 'profiles':
        result = writing_library.load(library, args.name)
        print(json.dumps(result.guide if args.name else result, ensure_ascii=False, indent=2))
        return 0
    if args.action == 'facts' and args.notes.resolve().is_relative_to(library.resolve()):
        raise ValueError('supply independent evidence outside the writing library')
    if args.action == 'rewrite' and (args.out.exists() or args.out.is_symlink()):
        raise ValueError('output must be a new file')
    use_nli = not getattr(args, 'rules_only', False)
    if use_nli and Path(sys.prefix).resolve() != (HOME / 'nli').resolve():
        py = HOME / 'nli/bin/python'
        if not py.is_file():
            raise RuntimeError('local inference environment missing, see references/local-rewriting.md')
        os.execv(str(py), [str(py), '-I', '-B', str(Path(__file__).resolve()), *sys.argv[1:]])
    src = read(args.source)
    if not src.strip():
        raise ValueError('empty source')
    model = Meaning(HOME) if use_nli else None
    if args.action == 'pair':
        report = paired_drafts(src, model, args)
    elif args.action == 'facts':
        report = audit_facts(src, read(args.notes), model)
    elif args.action == 'check':
        result = read(args.revision)
        profile = writing_library.load(library, args.profile, src) if args.profile is not None else None
        report = compare(src, result, model, args, profile)
    else:
        result, report = rewrite(src, model, args, read(args.voice) if args.voice else '')
        if read(args.source) != src:
            raise ValueError('source changed during editing')
        with os.fdopen(os.open(args.out, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as out:
            out.write(result.encode('utf-8'))
    if args.action != 'pair' and getattr(args, 'diff', False):
        report['diff'] = list(difflib.unified_diff(src.splitlines(), result.splitlines(),
                                                   'source','revision', lineterm=''))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(report['status'] == 'blocked')


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, ImportError, subprocess.TimeoutExpired) as error:
        print(json.dumps({'error': str(error)}), file=sys.stderr)
        sys.exit(2)
