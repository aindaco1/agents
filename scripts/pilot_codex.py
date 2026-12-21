#!/usr/bin/env python3
"""Native Codex single-skill adapter for pilot_harness.py. Use only in the guard."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


def rpc(server, method, params, request_id=None):
    message = {'method': method, 'params': params}
    if request_id is not None:
        message['id'] = request_id
    server.stdin.write(json.dumps(message) + '\n')
    server.stdin.flush()
    if request_id is None:
        return
    for line in server.stdout:
        response = json.loads(line)
        if response.get('id') == request_id:
            if 'error' in response:
                raise RuntimeError(f'Codex {method} failed')
            return response['result']
    raise RuntimeError(f'Codex closed before answering {method}')


def probe(executable, home, name):
    with subprocess.Popen([executable, 'app-server', '--stdio'], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as server:
        hello = rpc(server, 'initialize', {'clientInfo': {'name': 'pilot', 'version': '1.0'}}, 1)
        rpc(server, 'initialized', {})
        config = rpc(server, 'config/read', {'includeLayers': True, 'cwd': os.getcwd()}, 2)
        listing = rpc(server, 'skills/list', {'cwds': [os.getcwd()], 'forceReload': True}, 3)
    if server.returncode:
        raise RuntimeError('Codex discovery failed')
    user, = [Path(layer['name']['file']) for layer in config['layers']
             if layer['name']['type'] == 'user']
    matches = [Path(s['path']) for row in listing['data'] for s in row['skills']
               if s['name'] == name and s['enabled']]
    skill = home / 'skills' / name / 'SKILL.md'
    if hello['codexHome'] != str(home) or user != home / 'config.toml' or not user.is_file():
        raise RuntimeError('Unexpected Codex home or user configuration')
    if matches != [skill] or skill.resolve(strict=True) != skill:
        raise RuntimeError('Expected exactly one enabled skill in the isolated home')
    # A fresh fixture must yield one actual Codex state database, regardless of version.
    state, = home.glob('state_*.sqlite')
    with state.open('rb') as handle:
        if handle.read(16) != b'SQLite format 3\x00':
            raise RuntimeError('Invalid Codex state database')
    return dict(home=hello['codexHome'], root=str(user.parent), config=str(user),
                state_db=str(state), skills=str(skill.parent.parent), skill=name,
                skill_sha256=hashlib.sha256(skill.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('codex', type=Path)
    parser.add_argument('skill')
    parser.add_argument('phase', choices=['probe', 'run'])
    args = parser.parse_args()
    home = Path(os.environ['HERMES_HOME'])
    if not home.is_absolute() or home == Path.home() / '.codex' or any(
            os.environ.get(k) != str(home) for k in ['CODEX_HOME', 'CODEX_SQLITE_HOME']):
        parser.error('Use an isolated pilot home')
    if not args.codex.is_absolute() or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', args.skill):
        parser.error('Supply an absolute Codex executable and a skill slug')
    if args.phase == 'probe':
        print(json.dumps(probe(args.codex, home, args.skill)))
        return

    task = Path('task.txt').read_text()
    answer = Path('answer.txt')
    if not task.strip() or answer.exists() or answer.is_symlink():
        parser.error('Expected a fresh workspace with a nonempty task.txt')
    subprocess.run([args.codex, 'exec', '--skip-git-repo-check', '--ephemeral', '--json',
                    '--sandbox', 'read-only', '-c', 'features.shell_tool=false',
                    '-c', 'agents.enabled=false', '-c', 'web_search="disabled"',
                    '--output-last-message', answer, '-'],
                   input=f'Use ${args.skill}.\n{task}', text=True, check=True)
    if not answer.read_text().strip():
        raise RuntimeError('Missing Codex final answer')


if __name__ == '__main__':
    main()
