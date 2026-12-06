"""Offline binding of live task artifacts to recorded model responses.

This detects accidental attribution mistakes. Local records are not signed
attestation of the provider service and may not prove who operated that service.
"""
import hashlib
import json
import re
from .integrity import IntegrityError, files


def require(condition, message):
    if not condition:
        raise IntegrityError(message)


def verify(provider, candidate, task, row):
    generation = row.get('generation', {})
    if generation.get('kind') != 'llm-generated':
        return {'checked': False, 'reason': 'No native live-generation attribution'}
    list(files(provider))
    identity = json.loads((provider / 'availability.json').read_text())
    require(identity == generation['identity'], 'Provider identity differs from task attribution')
    require(identity['model'] == row['model'] and identity['provider'] == row['provider'], 'Provider/model mismatch')
    if identity['provider'] == 'ollama':
        require(bool(re.fullmatch('[0-9a-f]{64}', identity.get('digest', ''))), 'Missing full installed-model digest')
    contract = json.loads((candidate / 'contract.json').read_text())
    require(contract == row['specification'], 'Frozen contract changed')
    test_source = (task / 'tests/test_feature.py').read_text().rstrip()
    require((candidate / 'independent_tests.py').read_text().rstrip() == test_source, 'Frozen independent tests changed')
    patch = (task / 'solution/reference.patch').read_text()
    matches = {'contract': [], 'tests': [], 'implementation': []}
    for path in sorted(provider.glob('request-*.json')):
        record = json.loads(path.read_text())
        if record.get('status') != 'valid':
            continue
        require(record['identity'] == identity, 'Request identity differs from availability record')
        require(record['request']['model'] == row['model'], 'Requested model differs from task attribution')
        raw = record['response']
        mode = identity['provider']
        if mode == 'ollama':
            require(raw.get('model') == row['model'], 'Response model differs from requested local model')
        content = raw['message']['content'] if mode == 'ollama' else raw['choices'][0]['message']['content'] if mode == 'openai' else ''.join(b['text'] for b in raw['content'] if b.get('type') == 'text')
        require(hashlib.sha256(content.encode()).hexdigest() == record['response_sha256'], 'Model response hash mismatch')
        obj = json.loads(re.sub(r'^```(?:json)?\s*|\s*```$', '', content.strip()))
        if obj == contract:
            matches['contract'].append(path.name)
        if isinstance(obj.get('tests'), str) and obj['tests'].rstrip() == test_source:
            request = record['request']
            payload = json.loads(next(m['content'] for m in request['messages'] if m['role'] == 'user'))
            require(payload.get('frozen_contract') == contract and set(payload) == {'frozen_contract', 'baseline'}, 'Test author input was not independent of reference')
            matches['tests'].append(path.name)
        definitions = obj.get('definitions')
        if isinstance(definitions, list) and definitions:
            matching = True
            for definition in definitions:
                header = f"diff --git a/{definition['path']} b/{definition['path']}\n"
                section = patch.split(header, 1)[1].split('diff --git ', 1)[0] if header in patch else ''
                added = '\n'.join('+' + line for line in definition['source'].rstrip().splitlines())
                matching &= added in section
            if matching:
                matches['implementation'].append(path.name)
    require(all(matches.values()), 'Contract, tests or final implementation lack matching live response provenance')
    return {'checked': True, 'identity': identity, 'matching_requests': matches,
            'limitation': 'Unsigned local request/response provenance, not independent provider attestation.'}
