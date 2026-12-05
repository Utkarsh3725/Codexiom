# Add confirm_token

Implement a new opt-in interactive-input feature in src/click/termui.py.
Public API: `click.confirm_token and click.termui.confirm_token`. Interface: `confirm_token(text, token, *, attempts=1, case_sensitive=False, strip=False, err=False) -> bool`.

## Behavioral contract

- Prompt for a specified confirmation token up to attempts times and return True on the first match, False on exhaustion. Every entered line, including empty input, consumes an attempt; do not consume input after success.
- Apply optional strip to both the entered value and token, then Unicode casefold to both when case_sensitive=False. Otherwise require exact equality.
- Require token to be a nonempty string without CR or LF, remaining nonempty after optional stripping (ValueError), and attempts to be a positive integer excluding bool (ValueError). Validate before prompting.
- Use Click prompt behavior with text and suffix ": ", without showing a default or choices. Route prompts to stderr when err=True. EOF and keyboard interrupts retain Click Abort behavior; mismatches need no extra diagnostic.

## Existing functionality and scope

confirm accepts yes/no and prompt(confirmation_prompt=True) repeats user input. Neither verifies a predetermined token with a finite attempt budget. This is typed-phrase confirmation, not authentication.

Preserve all existing APIs and defaults. Add a meaningful public docstring.
Modify Click source only under src/click/. Do not change existing tests,
configuration, environment or verifier. Add no dependencies or network access.
Run `python -m pytest tests` from /app for upstream regressions.
