"""Synthetic fixtures only. Neither an installed skill nor a live model is required."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

TOOL = Path(__file__).resolve().parents[1] / "skills/creative/humanizer/scripts/humanize.py"


@pytest.fixture
def editor(monkeypatch, tmp_path):
    sys_path = list(sys.path)
    spec = importlib.util.spec_from_file_location("local_humanizer", TOOL)
    result = importlib.util.module_from_spec(spec)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    monkeypatch.setattr(sys, "path", sys_path)
    monkeypatch.delitem(sys.modules, 'preserve', raising=False)
    spec.loader.exec_module(result)
    monkeypatch.setattr(result, "HOME", tmp_path)
    yield result
    sys.modules.pop('preserve', None)


class Predictor:
    def score(self, a, b):
        return .99

    def tokens(self, s):
        return len(s.split())


@pytest.mark.parametrize("left,right", [
    ("I brought 42 seats and 16 tickets.", "I brought 42 tickets and 16 seats."),
    ("Rosa met Jon.", "Jon met Rosa."),
    ("I may return.", "I will return."),
    ("She left because the room was cold.", "The room was cold because she left."),
    ("I can open.", "I can not open."),
    ("Fee $12.", "Fee $13."),
    ("Mara called it \"fine work\".", "Mara called it \"great work\"."),
    ("The show ended.", "The show ended. We sold out."),
    ("At noon.\r\n", "At noon.\n"),
    ("The venue was full.", "The venue was full?"),
    ("# Heading", "# Other"),
    ("~~~\nThe first take.\n~~~", "~~~\nThe last take.\n~~~"),
])
def test_rejects_even_overconfident_model(editor, left, right):
    assert editor.verify(left, right, Predictor())["status"] == "blocked"


def test_support_in_each_direction(editor):
    class OneWay(Predictor):
        def score(self, a, b):
            return .98 if len(a) > len(b) else .1
    assert editor.verify("We left early.", "We left.", OneWay())["status"] == "blocked"


def test_exact_context_limit(editor):
    class Long(Predictor):
        def score(self, a, b):
            return None
    report = editor.verify("We are here.", "We arrived.", Long())
    assert "context limit" in report["flags"]


def test_protect_selected_prose(editor):
    assert editor.verify('I left.', 'I ran.', Predictor(), keep=[1])['status'] == 'blocked'
    assert editor.verify('I left.', 'I ran.', Predictor(), protect=['left'])['status'] == 'blocked'
    with pytest.raises(ValueError):
        editor.verify("We left.", "We left.", None, protect=["invisible"])


def test_reject_imported_voice(editor):
    assert editor.novel_overlap("The cat sat.", "The cat sat on the cold concrete floor.",
                                "A box sat on the cold concrete floor.")


def opts(editor, *args):
    return editor.parser().parse_args(["rewrite", "a", "--out", "b", *args])


@pytest.mark.parametrize('engine', ['hip', 'smaug'])
def test_splice_safe_sentence_retains_unsafe_one(editor, monkeypatch, engine):
    def fake(*args):
        yield "We left because the play ended. The venue will refund 44 tickets."
    monkeypatch.setattr(editor, "candidates", fake)
    source = "We left due to the fact that the play ended. The venue may refund 42 tickets."
    result, report = editor.rewrite(source, Predictor(), opts(editor, '--engine',engine))
    assert result == "We left because the play ended. The venue may refund 42 tickets."
    assert report['status'] == 'review'
    assert report['selection'][0]['sentences'][0]['choice'] == engine+'-1'
    rejected = report['selection'][0]['sentences'][1]['trials'][0]['flags']
    assert 'commitment' in rejected and 'quantities' in rejected


@pytest.mark.parametrize('engine', ['hip', 'smaug'])
def test_unaligned_result_is_never_spliced(editor, monkeypatch, engine):
    monkeypatch.setattr(editor, "candidates", lambda *args: ["We left."])
    src = "We went home. Nobody spoke."
    assert editor.rewrite(src, Predictor(), opts(editor, '--engine',engine))[0] == src


def test_smaug_inference_private_separate_and_complete(editor, monkeypatch):
    prompts = []
    source = 'I waited in order to hear the announcement.'
    def run(cmd, **kwargs):
        get = lambda flag: cmd[cmd.index(flag)+1]
        prompt = Path(get('-f'))
        prompts.append(prompt)
        assert source not in ' '.join(cmd)
        assert '--offline' in cmd and '--lora' not in cmd
        assert get('-m') == str(editor.HOME / 'Smaug-Humanizer-Q8_0.gguf')
        assert get('-r') == '<end_of_turn>'
        assert get('--seed') == str(16+len(prompts))
        assert prompt.read_text().endswith(source+'<end_of_turn>\n<start_of_turn>model\n')
        assert kwargs['timeout'] <= 150 and kwargs['stdin'] == subprocess.DEVNULL
        tail = '<end_of_turn>extra words' if len(prompts)==1 else ''
        return subprocess.CompletedProcess(cmd, 0, 'I waited to hear the announcement.'+tail)
    monkeypatch.setattr(editor.subprocess, 'run', run)
    assert list(editor.candidates(source, 17, 2, 'smaug')) == ['I waited to hear the announcement.', '']
    assert not prompts[0].exists()


def test_hip_keeps_qwen_format_and_adapter(editor, monkeypatch):
    calls = []
    def run(cmd, **kwargs):
        calls.append(cmd)
        assert cmd[cmd.index('--lora')+1] == str(editor.HOME / editor.ADAPTER)
        assert cmd[cmd.index('-m')+1] == str(editor.HOME / editor.MODEL)
        assert Path(cmd[-1]).read_text().startswith('<source_text>')
        return subprocess.CompletedProcess(cmd, 0, 'We left to eat.</target_text>')
    monkeypatch.setattr(editor.subprocess, 'run', run)
    editor.rewrite('We left in order to eat.', Predictor(), opts(editor, '--engine', 'hip'))
    assert len(calls) == 1


def fake_mlx_files(editor):
    for path in ('mlx/bin/python', editor.MLX_MODEL+'/model.safetensors'):
        f = editor.HOME / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.touch()


def test_default_mlx_document_private_batched_and_verified(editor, monkeypatch):
    fake_mlx_files(editor)
    calls = []
    src = ('We left in order to eat.\r\nKeep the secret.\r\n\r\n'
           'The venue may refund 42 tickets.\r\n# Private title\r\n')
    voice = 'This separate writing sample should guide the choices without ever crossing the pipe to the model that generates the prose.'
    def run(cmd, **kw):
        calls.append(cmd)
        assert cmd[0] == str(editor.HOME / 'mlx/bin/python') and '-IB' in cmd
        assert cmd[-1] == str(editor.HOME / editor.MLX_MODEL) and '--lora' not in cmd
        assert kw['env']['HF_HUB_OFFLINE']=='1' and 'HF_TOKEN' not in kw['env']
        assert 'We left' not in str(cmd) and voice not in kw['input']
        assert 'secret' not in kw['input'] and 'Private title' not in kw['input']
        req = json.loads(kw['input'])
        assert [row[0] for row in req] == [17,18,29,30]
        assert req[0][2] == req[1][2] and req[2][2].endswith('42 tickets.')
        return subprocess.CompletedProcess(cmd,0,json.dumps([
            'We left to eat.', '', 'The venue will refund 44 tickets.', 'It closed. We paid.']))
    monkeypatch.setenv('HF_TOKEN','test')
    monkeypatch.setattr(editor.subprocess, 'run', run)
    args = opts(editor,'--keep','2','--draws','2')
    assert args.engine == 'mlx'
    result, report = editor.rewrite(src, Predictor(), args, voice)
    assert len(calls)==1 and result == src.replace('in order to','to')
    assert report['generator']=='mlx' and report['checks']=='rules+nli'
    a,b=report['selection'][2]['sentences'][0]['trials']
    assert {'commitment','quantities'} <= set(a['flags'])
    assert 'unaligned or incomplete' in b['flags']
    assert report['selection'][0]['sentences'][0]['choice']=='mlx-1'


def test_auto_selective_mlx_and_trim_offline(editor, monkeypatch):
    source='We waited in order to listen.\nWe drove home.'
    calls=[]
    def generate(jobs, seed, count):
        calls.append(jobs)
        return {0:['We waited to listen.']}
    monkeypatch.setattr(editor,'mlx_drafts',generate)
    for mode in ['auto','trim']:
        result,r=editor.rewrite(source, Predictor(),opts(editor,'--engine',mode))
        assert result=='We waited to listen.\nWe drove home.'
        assert r['generator']==('mlx' if mode=='auto' else None)
    assert calls==[{0:'We waited in order to listen.'}]


def test_missing_mlx_cannot_fallback(editor):
    with pytest.raises(RuntimeError,match='MLX environment'):
        editor.rewrite('We drove home.', Predictor(), opts(editor))


@pytest.mark.parametrize('code,reply', [(1,''),(0,'bad'),(0,'[]'),(0,'[null]')])
def test_bad_mlx_response_is_an_error(editor,monkeypatch,code,reply):
    fake_mlx_files(editor)
    monkeypatch.setattr(editor.subprocess,'run',
                        lambda cmd,**kw:subprocess.CompletedProcess(cmd,code,reply))
    with pytest.raises(RuntimeError,match='MLX'):
        editor.rewrite('We drove home.', Predictor(), opts(editor))


def test_mlx_meaning_and_protection(editor,monkeypatch):
    class Mismatch(Predictor):
        def score(self,a,b):
            return .15 if 'canceled' in b else .98
    src = 'It is worth noting that we postponed the show.'
    monkeypatch.setattr(editor,'mlx_drafts',lambda *args:{0:['We canceled the show.']})
    result,r=editor.rewrite(src,Mismatch(),opts(editor,'--protect','postponed'))
    assert result==src
    flags=r['selection'][0]['sentences'][0]['trials'][0]['flags']
    assert {'meaning needs review','protected wording'} <= set(flags)


def test_mlx_truncated_output_rejected(editor):
    from types import SimpleNamespace
    spec=importlib.util.spec_from_file_location('worker',TOOL.with_name('mlx_rewrite.py'))
    worker=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(worker)
    tok=SimpleNamespace(apply_chat_template=lambda *a,**k:[1,2])
    mx=SimpleNamespace(random=SimpleNamespace(seed=lambda n:None))
    for reason,expected in [('length',''),('stop','A sentence.')]:
        def stream(*args,**kw):
            yield SimpleNamespace(text='A sentence.',finish_reason=reason)
        assert worker.generate(None,tok,[4,30,'test'],mx,stream,None,[])==expected


def test_smaug_cannot_skip_entailment_or_fallback(editor, monkeypatch):
    class Mismatch(Predictor):
        def score(self, a, b):
            return .02 if 'canceled' in b else .99
    def run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, 'We canceled the show.<end_of_turn>')
    monkeypatch.setattr(editor.subprocess, 'run', run)
    args = opts(editor, '--engine','smaug')
    src = 'It is worth noting that we postponed the show.'
    result, report = editor.rewrite(src, Mismatch(), args)
    assert result == src
    assert 'meaning needs review' in report['selection'][0]['sentences'][0]['trials'][0]['flags']
    monkeypatch.setattr(editor.subprocess, 'run', lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1))
    with pytest.raises(RuntimeError, match='smaug local inference failed'):
        editor.rewrite(src, Predictor(), args)


def test_keep_markup_and_line_breaks(editor, monkeypatch):
    def no_model(*args):
        raise AssertionError("unexpected generation")
    monkeypatch.setattr(editor, 'candidates', no_model)
    data = '# Heading\r\n\r\n"Keep it," she said.\r\n~~~\r\nWe work in order to eat.\r\n~~~\r\nIt is important to note that we left.\r\n'
    assert editor.rewrite(data, Predictor(), opts(editor, '--keep','7'))[0] == data
    with pytest.raises(ValueError):
        editor.rewrite(data, Predictor(), opts(editor, '--only','99'))


def test_existing_output_survives(tmp_path):
    src = tmp_path / 'source.txt'
    src.write_text("We need the keys.")
    p = subprocess.run([sys.executable, "-IB", TOOL, "rewrite", src, "--out", src],
                       env={"HOME":str(tmp_path)}, capture_output=True)
    assert p.returncode != 0 and src.read_text() == "We need the keys."


def test_rules_only_cli(tmp_path):
    a,b = tmp_path/'a',tmp_path/'b'
    a.write_text("We may pay $10.")
    b.write_text("We will pay $10.")
    p = subprocess.run([sys.executable, "-IB", TOOL, "check", a,b,"--rules-only"],
                       env={"HOME":str(tmp_path)}, capture_output=True)
    report = json.loads(p.stdout)
    assert p.returncode == 1 and report['checks'] == 'rules only'
    assert 'commitment' in report['flags']


def test_document_limit_allows_shorter_sentence_without_padding(editor):
    same = "We know who left the lights on in the hall and who came back to turn them off."
    old = "We waited in order to listen.\n" + same
    new = "We waited to listen.\n" + same
    assert editor.verify(old, new, Predictor(), strict=True)['status'] == 'review'
    assert editor.verify(old.splitlines()[0], new.splitlines()[0], Predictor(),
                         strict=True)['flags'] == ['length']


def test_document_rollback_records_reason(editor):
    src = 'We left in order to eat.'
    output, r = editor.rewrite(src, Predictor(), opts(editor,'--strict','--engine','trim'))
    assert output == src
    assert r['status'] == 'unchanged'
    assert r['reverted_document_for'] == ['length']


def test_facts_separate_from_preservation(editor):
    draft = 'We will refund 16 tickets. The door opens at noon.'
    notes = 'The door opens at noon.\n\nWe may refund 16 tickets.'
    assert editor.verify(draft, draft, Predictor())['status'] == 'unchanged'
    result = editor.audit_facts(draft, notes, Predictor())
    assert result['status'] == 'blocked'
    a, b = result['claims']
    assert a['flags'] and a['evidence'][0]['note_line'] == 3
    assert 'commitment' in a['evidence'][0]['flags']
    assert not b['flags'] and b['evidence'][0]['exact']
    assert draft.split('.')[0] not in json.dumps(result)


def test_facts_ambiguous_and_missing(editor):
    draft = 'The hall holds 10 seats.\nA cat slept outside.'
    notes = 'The hall holds 10 seats.\nThe hall holds 15 seats.'
    a, b = editor.audit_facts(draft, notes, Predictor())['claims']
    assert 'nearby evidence differs' in a['flags']
    assert b['line'] == 2 and b['flags'] == ['no close evidence']


def test_facts_guard_inputs(editor):
    for notes in ['\n', 'A new print.\n']:
        with pytest.raises(ValueError):
            editor.audit_facts('A new print.', notes, Predictor())


def test_facts_consistent(editor):
    result = editor.audit_facts('The key was under the mat.', 'Opening day.\nThe key was beneath the mat.', Predictor())
    assert result['status'] == 'review'
    assert result['claims'][0]['evidence'][0]['note_line'] == 2


def test_facts_many_lookalikes(editor):
    result = editor.audit_facts("The seats are free.", "The seats are free.\n" * 4, Predictor())
    assert result['status'] == 'blocked'
    assert 'too many similar records' in result['claims'][0]['flags']


@pytest.fixture
def library(editor, tmp_path):
    import hashlib
    # HOME points to the versioned model runtime within the test user's data.
    editor.HOME = tmp_path/'1'
    folder = tmp_path/'writing-library'
    (folder/'texts').mkdir(parents=True)
    doc = dict(version=1, author='Tester', language='en', documents=[], profiles={})
    for i,(genre, text) in enumerate([
        ('essay', 'She brought her yellow coat to the empty station before it started to rain. I left. It rained. We waited a while.'),
        ('essay', 'The red ball rolled down the hill. The grey cat jumped over the fence. We said goodbye and then went home.'),
        ('newsletter', 'We left because the play ended. Come next week! Do you like the new space? I hope we see you then.'),
    ]):
        key = 'article-'+str(i)
        doc['profiles'][genre] = dict(use='Guide', guidance=['Private editorial note'])
        (folder/'texts'/(key+'.txt')).write_text(text)
        doc['documents'].append(dict(id=key, author='Tester', profile=genre, origin='published',
                                     url='https://example.test/'+key,
                                     sha256=hashlib.sha256(text.encode()).hexdigest()))
    (folder/'catalog.json').write_text(json.dumps(doc))
    return folder


def test_profile_guide_and_balancing(editor, library):
    profiles = editor.writing_library
    assert profiles.load(library)['profiles']['essay']['documents'] == 2
    p = profiles.load(library, 'essay')
    assert p.guide['guidance'] == ['Private editorial note']
    assert 'yellow coat' not in json.dumps(p.guide)
    assert p.target('I left.')[0] < p.target('We brought the coats down to the shop.')[0]
    # Each article contributes equally in the middle band regardless of length.
    assert p.targets[1][0] == pytest.approx((14 + (7+7+7)/3)/2)
    source = (library/'texts/article-0.txt').read_text()
    assert profiles.load(library, 'essay', source).summary['documents'] == 1
    with pytest.raises(ValueError, match='independent'):
        profiles.load(library, 'newsletter', (library/'texts/article-2.txt').read_text())
    assert not p.overlaps(source, source)
    assert not p.overlaps('', 'A while the red ball rolled.')


def test_profile_prompt_privacy_and_cross_profile_block(editor, monkeypatch, library):
    fake_mlx_files(editor)
    def run(cmd, **kw):
        prompt = json.loads(kw['input'])[0][2]
        assert 'practical consequences' in prompt
        assert all(s not in prompt for s in ('Private editorial note','Tester','yellow coat','Come next week'))
        return subprocess.CompletedProcess(cmd, 0, json.dumps(['We left because the play ended.']))
    monkeypatch.setattr(editor.subprocess, 'run', run)
    src = 'We left due to the fact that the play ended.'
    edit, report = editor.rewrite(src, Predictor(), opts(editor, '--profile','essay'))
    assert edit == src and report['profile']['documents'] == 2
    assert 'voice sample overlap' in report['selection'][0]['sentences'][0]['trials'][0]['flags']
    assert 'yellow coat' not in json.dumps(report)
    assert editor.rewrite(src, Predictor(), opts(editor, '--engine','trim'))[0] != src


@pytest.mark.parametrize('mutation',['wrong_author','changed','duplicate','path','link','missing','unknown'])
def test_profile_input_errors(editor, library, mutation):
    cat = library/'catalog.json'
    data = json.loads(cat.read_text())
    doc = data['documents'][0]
    first = library/'texts/article-0.txt'
    if mutation == 'wrong_author':
        doc['author'] = 'Somebody else'
    elif mutation == 'changed':
        first.write_text('Replaced with new prose.')
    elif mutation == 'duplicate':
        data['documents'].append(doc)
    elif mutation == 'path':
        doc['id'] = '../secret'
    elif mutation == 'link':
        original = first.rename(library/'moved.txt')
        first.symlink_to(original)
    elif mutation == 'missing':
        first.rename(library/'moved.txt')
    cat.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        editor.writing_library.load(library, 'unknown' if mutation=='unknown' else 'essay')


def test_profile_cli_control_and_fact_separation(editor, library, tmp_path):
    home = tmp_path/'home'
    base = home/'.local/share/dustwave/humanizer'
    base.mkdir(parents=True)
    library = library.rename(base/'writing-library')
    def call(*args):
        return subprocess.run([sys.executable, '-IB', TOOL, *args], capture_output=True,
                              env={'HOME':str(home)}, text=True)
    a,b = tmp_path/'before',tmp_path/'after'
    a.write_text('We left due to the fact that the play ended.')
    b.write_text('We left because the play ended.')
    assert call('profiles','essay').returncode == 0
    assert call('check',a,b,'--rules-only').returncode == 0
    checked = call('check',a,b,'--profile','essay','--rules-only')
    assert checked.returncode == 1
    assert 'voice sample overlap' in json.loads(checked.stdout)['flags']
    error = call('rewrite',a,'--profile','essay','--out',tmp_path/'output','--voice',b)
    assert error.returncode == 2 and 'not allowed' in error.stderr
    link = tmp_path/'other-notes.txt'
    link.symlink_to(library/'texts/article-0.txt')
    denied = call('facts',a,link)
    assert denied.returncode == 2 and 'independent evidence' in denied.stderr
    assert call('facts',a,b,'--profile','essay').returncode == 2


def test_voice_cannot_override_verification(editor, monkeypatch, library):
    def generate(jobs, seed, count, cue):
        return {0:['We will sell 13 tickets.']}
    monkeypatch.setattr(editor, 'mlx_drafts', generate)
    source='We may sell 12 tickets.'
    out,rep=editor.rewrite(source,Predictor(),opts(editor,'--profile','newsletter'))
    assert out == source
    flags = rep['selection'][0]['sentences'][0]['trials'][0]['flags']
    assert {'quantities','commitment'} <= set(flags)


@pytest.mark.parametrize('genre', ['action','dialogue','narration','treatment'])
def test_supplied_script_profile(editor, library, genre):
    cat = library/'catalog.json'
    data = json.loads(cat.read_text())
    doc = data['documents'][-1]
    doc.pop('url')
    doc.update(origin='supplied', source_sha256='7'*64, profile=genre)
    data['profiles'][genre] = data['profiles'].pop('newsletter')
    cat.write_text(json.dumps(data))
    profile = editor.writing_library.load(library,genre)
    assert profile.guide['documents'] == 1
    assert profile.cue != editor.writing_library.CUES['essay']
    assert 'Come next week' not in profile.cue
    doc['source_sha256']=''
    cat.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        editor.writing_library.load(library,genre)


def pair_options(editor, root, source, *options):
    path = root/'input.txt'
    path.write_text(source)
    return editor.parser().parse_args(['pair', str(path), '--out-dir', str(root/'review'), *options])


def set_preferences(editor, library, **overrides):
    prefs = dict(version=1, owner_sha256=editor.digest('Tester'),
                 suggestions={'essay':['natural_contractions','practical_detail']},
                 observations=[{'engine':'smaug', 'comment':'Never put these words in an instruction'}])
    (library/'reading-preferences.json').write_text(json.dumps(dict(prefs, **overrides)))


def test_local_suggestions_never_pick_engine_or_leak_readings(editor, library):
    set_preferences(editor, library)
    p = editor.writing_library.load(library, 'essay')
    assert 'Use contractions' in p.cue and 'practical details' in p.cue
    assert 'Never put' not in p.cue and 'smaug' not in json.dumps(p.guide)
    assert 'Use contractions' not in editor.writing_library.load(library,'newsletter').cue
    assert opts(editor, '--profile', 'essay').engine == 'mlx'
    assert opts(editor, '--engine','hip').engine == 'hip'
    set_preferences(editor, library, suggestions={'essay':['unreviewed instruction']})
    with pytest.raises(ValueError):
        editor.writing_library.load(library,'essay')
    set_preferences(editor, library, owner_sha256='someone else')
    with pytest.raises(ValueError):
        editor.writing_library.load(library,'essay')


@pytest.mark.parametrize('flip',[0,1])
def test_pair_uses_same_source_and_checks_unchanged_claims(editor, library, tmp_path, monkeypatch, flip):
    set_preferences(editor,library)
    original = 'We waited in order to hear the bell.'
    protected = 'The venue may refund 18 tickets.'
    source = original+'\n'+protected
    notes = tmp_path/'notes.txt'
    notes.write_text('The venue will refund 18 tickets.\nWe waited to hear the bell.')
    args = pair_options(editor,tmp_path,source,'--keep','2','--only','1','--profile','essay',
                        '--notes',str(notes),'--diff','--seed','103')
    calls = []
    def mlx(jobs,seed,count,cue):
        assert jobs == {0:original}
        calls.append((jobs[0],seed,count,cue))
        return {0:['We waited to hear the bell.']}
    def other(text,seed,count,engine,cue):
        assert engine == 'smaug'
        calls.append((text,seed,count,cue))
        return [original]
    monkeypatch.setattr(editor, 'mlx_drafts', mlx)
    monkeypatch.setattr(editor, 'candidates', other)
    monkeypatch.setattr(editor.secrets, 'randbelow', lambda n:flip)
    summary = editor.paired_drafts(source,Predictor(),args)
    assert len(calls)==2 and calls[0]==calls[1] and calls[0][:3]==(original,103,1)
    assert summary == dict(status='blocked', full=False, distinct=True, evidence_checked=True)
    key = json.loads((args.out_dir/'key.json').read_text())
    assert key['versions']['A']['engine']==('smaug' if flip else 'mlx')
    for name,detail in key['versions'].items():
        out = args.out_dir/(name+'.txt')
        assert not out.stat().st_mode & 0o077 and not args.out_dir.stat().st_mode & 0o077
        assert out.read_text().endswith(protected)
        assert editor.digest(out.read_text())==detail['edit_sha256']
        assert detail['evidence']['status']=='blocked'
        assert detail['evidence']['claims'][1]['flags']
        assert detail['selection'][1]['choice']=='protected'
    with pytest.raises(ValueError,match='fresh'):
        editor.paired_drafts(source,Predictor(),args)


def test_full_pair_checks_all_text_and_preserves_paragraphs(editor,library,tmp_path,monkeypatch):
    source='We may leave at noon.\n\nThe hall has 15 seats.'
    args=pair_options(editor,tmp_path,source,'--profile','essay','--full')
    fake_mlx_files(editor)
    prompts=[]
    def run(cmd, **kw):
        if '--paragraphs' in cmd:
            prompts.append(json.loads(kw['input'])[0][2])
            return subprocess.CompletedProcess(cmd,0,json.dumps([source.replace('15','16')]))
        assert '--offline' in cmd
        prompts.append(Path(cmd[-1]).read_text().split('user\n',1)[1].split('<end_of_turn>')[0])
        return subprocess.CompletedProcess(cmd,0,source.replace('may','will')+'<end_of_turn>')
    monkeypatch.setattr(editor.subprocess,'run',run)
    report=editor.paired_drafts(source,Predictor(),args)
    assert report['status']=='blocked' and report['full'] and not report['evidence_checked']
    assert prompts[0]==prompts[1] and source in prompts[0] and 'entire passage' in prompts[0]
    key=json.loads((args.out_dir/'key.json').read_text())
    for label,r in key['versions'].items():
        assert '\n\n' in (args.out_dir/(label+'.txt')).read_text()
        assert ('quantities' if r['engine']=='mlx' else 'commitment') in r['flags']


@pytest.mark.parametrize('case',['protected','heading','quoted','stale','unavailable','missing','reference'])
def test_pair_fails_before_publishing(editor,library,tmp_path,monkeypatch,case):
    source={'heading':'# Chapter','quoted':'She said "No." '}.get(case,'We left early.')
    options=['--keep','1'] if case=='protected' else []
    if case=='reference':
        ref=library/'texts/article-0.txt'
        options=['--notes',str(ref)]
    args=pair_options(editor,tmp_path,source,'--full',*options)
    def mlx(*a,**kw):
        assert case not in ('protected','heading','quoted','reference')
        return {0:[source]}
    def smaug(*a,**kw):
        if case=='stale':
            args.source.write_text('A newer version.')
        if case=='unavailable':
            raise RuntimeError('offline engine missing')
        return iter(['' if case=='missing' else source])
    monkeypatch.setattr(editor,'mlx_drafts',mlx)
    monkeypatch.setattr(editor,'candidates',smaug)
    with pytest.raises((ValueError,RuntimeError)):
        editor.paired_drafts(source,Predictor(),args)
    assert not args.out_dir.exists()


def test_pair_rejects_voice_copy_as_evidence(editor,library,tmp_path):
    sample = (library/'texts/article-0.txt').read_text()
    voice, notes = tmp_path/'voice.txt', tmp_path/'notes.txt'
    voice.write_text(sample)
    notes.write_text(sample)
    source = 'We left early.'
    args = pair_options(editor,tmp_path,source,'--voice',str(voice),'--notes',str(notes))
    with pytest.raises(ValueError, match='separate evidence'):
        editor.paired_drafts(source,Predictor(),args)
    assert not args.out_dir.exists()


def test_unaligned_passage_stays_blocked_with_high_scores(editor,tmp_path):
    source = 'We left early. We heard the bell.'
    revision = 'We left early.\nWe heard the bell.'
    args = pair_options(editor,tmp_path,source,'--full')
    report = editor.compare(source,revision,Predictor(),args)
    assert report['passage_entailment'] == dict(forward=.99,reverse=.99)
    assert report['status']=='blocked'
