# Codexiom factory run

- Run: `phase3-harbor-42-a`
- Repository: `https://github.com/pallets/click`
- Baseline: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- Strategy: `rules`
- Seed: 42
- Requested: 5
- Validated and accepted: **4**
- Rejected: 6
- Unvalidated drafts: 0

| Task | Rule / category | NOP | Oracle | Feature tests | Passing regressions |
|---|---|---:|---:|---:|---:|
| confirm_token | token-confirm | 0.0 | 1.0 | 22/22 | 2434 |
| assert_output_lines | output-assertion | 0.0 | 1.0 | 20/20 | 2434 |
| echo_records | records | 0.0 | 1.0 | 14/14 | 2434 |
| PrefixGroup | prefix-command | 0.0 | 1.0 | 16/16 | 2434 |

## Rejected candidates

- ListFormatter: oracle: expected every feature test to pass; got {'pass': 13, 'fail': 1}
- confirm_token: Duplicate public API
- PrefixGroup: Duplicate public API
- assert_output_lines: Duplicate public API
- echo_records: Duplicate public API
- ListFormatter: oracle: expected every feature test to pass; got {'pass': 13, 'fail': 1}

## Limitations

The upstream default suite excludes stress tests. Exact-symbol novelty checks do not prove semantic novelty. Multi-module specifications include baseline overlap reviews. Rule mode uses finite feature grammars; it is not a live LLM. Live mode requires authorized model access. Each accepted row must have genuine Harbor and verifier evidence. Drafts are not accepted tasks.
