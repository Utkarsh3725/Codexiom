"""Aggregate measured generation timings without inventing missing metrics."""
from collections import Counter
import json
from pathlib import Path


def summarize(directory: Path):
    records = [json.loads(p.read_text()) for p in sorted((directory / 'provider').glob('request-*.json'))]
    responses = [r['response'] for r in records if isinstance(r.get('response'), dict)]
    manifest_path = directory / 'dataset_manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
    totals = {key: sum(r[key] for r in responses if type(r.get(key)) in (int, float)) if any(type(r.get(key)) in (int, float) for r in responses) else None
              for key in ('prompt_eval_count', 'prompt_eval_cached_count', 'eval_count', 'total_duration', 'load_duration', 'prompt_eval_duration', 'eval_duration')}
    native = any('eval_duration' in r for r in responses)
    return {'scope': 'Recorded requests, including rejected outputs; cumulative inference work is not elapsed run time.',
            'request_records': len(records), 'responses_received': len(responses),
            'request_statuses': dict(Counter(r.get('status', 'unfinished-or-interrupted') for r in records)),
            'recorded_wall_seconds': round(sum(r.get('wall_seconds', 0) for r in records), 3),
            'run_performance': manifest.get('performance'),
            'native_ollama_totals': totals if native else None,
            'decode_tokens_per_second': round(totals['eval_count'] / (totals['eval_duration'] / 1e9), 3) if totals['eval_duration'] else None,
            'accepted_task_executions': len(manifest.get('accepted', [])),
            'attribution': dict(Counter(r['provider'] for r in manifest.get('accepted', []))),
            'limitations': ['Missing timing/token fields remain unavailable; no estimates are substituted.',
                           'Model outputs are not promised reproducible even with a fixed seed.',
                           'This is one local machine and workload, not a general benchmark.']}
