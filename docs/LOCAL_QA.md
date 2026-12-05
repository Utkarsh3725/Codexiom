# Local implementation QA (not Harbor evidence)

Authoring sandbox: Python 3.13.5, pytest 9.0.2, Linux. Source extracted from the verified baseline archive; every patch applied to a separate fresh copy. No Docker daemon was available. Feature tests were run on baseline and on the corresponding reference source. No actual Harbor rewards were measured in this sandbox.

| Draft | Baseline feature failures | Reference feature passes | Collection errors |
|---|---:|---:|---:|
| 01-delimited-text | 24 | 24 | 0 |
| 02-int-multiple | 26 | 26 | 0 |
| 03-float-finite | 12 | 12 | 0 |
| 04-text-canonical | 14 | 14 | 0 |
| 05-int-excluded | 24 | 24 | 0 |
| 06-text-length | 26 | 26 | 0 |
| 07-text-prefix | 22 | 22 | 0 |
| 08-delimited-int | 24 | 24 | 0 |
| 09-int-multiple-excluded | 28 | 28 | 0 |
| 10-text-canonical-length | 27 | 27 | 0 |
| 11-text-canonical-prefix | 27 | 27 | 0 |

Total: 254 feature tests per side; the first five drafts account for 100 tests.

## Targeted upstream regressions

Executed `tests/test_types`, `tests/test_options.py`, `tests/test_arguments.py`, `tests/test_basic.py`, `tests/test_imports.py`. This is a subset, not the entire upstream suite.

| Source | Result |
|---|---|
| baseline | 970 passed in 2.74s |
| 01-delimited-text | 970 passed in 2.94s |
| 02-int-multiple | 970 passed in 2.70s |
| 03-float-finite | 970 passed in 2.64s |
| 04-text-canonical | 970 passed in 2.63s |
| 05-int-excluded | 970 passed in 2.69s |

Actual complete default Linux suite and Harbor validation for generated packages remain pending on the participant machine. Existing fixture evidence is separate.
