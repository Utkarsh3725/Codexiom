# Add PrefixGroup

Implement a new opt-in command-resolution feature in src/click/core.py.
Public API: `click.PrefixGroup and click.core.PrefixGroup`. Interface: `PrefixGroup(*args, min_prefix=2, **kwargs), a Group subclass`.

## Behavioral contract

- Exact command names always win, including hidden commands. Otherwise resolve a unique visible command whose registered name starts with the requested token, case sensitively.
- Prefix tokens shorter than min_prefix and unknown tokens return None from get_command. Exclude hidden commands from abbreviation matching. Resolve against current registered commands on every call.
- Ambiguous prefixes raise UsageError mentioning all matches in sorted order; return None instead during resilient parsing. CLI invocations must retain ordinary Click usage-error exit behavior.
- Require min_prefix to be a positive integer excluding bool (ValueError). Existing Group decorators, command options, help and completion must continue working; list_commands lists canonical names only.
- Export PrefixGroup from click and click.core. Regular Group behavior must remain unchanged.

## Existing functionality and scope

Group.get_command uses exact lookup; resolve_command supports token normalization and NoSuchCommand suggestions. Custom Group subclasses can implement abbreviation. This promotes a bounded opt-in policy to a built-in API; it does not claim a new command-resolution concept.

Preserve all existing APIs and defaults. Add a meaningful public docstring.
Modify Click source only under src/click/. Do not change existing tests,
configuration, environment or verifier. Add no dependencies or network access.
Run `python -m pytest tests` from /app for upstream regressions.
