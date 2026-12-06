"""Reviewed behavioral coverage mapped to actual generated test functions.

This is an auditable review map, not inferred proof of exhaustive coverage.
Execution and mutation evidence remain separate from static test inspection.
"""
import ast
import hashlib

DIMENSIONS = ('positive', 'negative', 'boundary', 'invalid-input', 'defaults', 'backward-compatibility', 'error-handling', 'integration')
MAP = {
 'records': ('test_records', 'test_invalid_record_retains_prior_output', 'test_numbering_boundaries', 'test_configuration_before_consumption', 'test_defaults_and_empty', None, 'test_invalid_record_retains_prior_output', 'test_cli_routing_and_color'),
 'list-format': ('test_wrapping_and_empty', 'test_invalid_options', 'test_width_validation_and_number_growth', 'test_string_requirement_and_negative_start', 'test_default_policy_and_append', None, 'test_invalid_options', 'test_custom_context_integration'),
 'prefix-command': ('test_lookup', 'test_ambiguity_and_resilient_parsing', 'test_minimum_boundary', 'test_invalid_minimum', 'test_default_minimum', 'test_decorator_options_help_and_completion', 'test_ambiguity_and_resilient_parsing', 'test_decorator_options_help_and_completion'),
 'token-confirm': ('test_confirmation', 'test_confirmation', 'test_exhaustion_and_combined_normalization', 'test_invalid_before_prompt', 'test_confirmation', None, 'test_eof_aborts', 'test_stop_consuming_after_success_and_stderr'),
 'output-assertion': ('test_matching', 'test_matching', 'test_normalize_expected_empty_lines', 'test_invalid_expected', 'test_default_policy', None, 'test_matching', 'test_stream_selection'),
}


def audit(candidate, feature_ids=(), regression_ids=()):
    source = candidate['tests']
    tree = ast.parse(source)
    tests = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')}
    private = sorted({n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr.startswith('_') and not n.attr.startswith('__')})
    rows = []
    names = MAP.get(candidate['families'][0], (None,) * len(DIMENSIONS))
    for dimension, name in zip(DIMENSIONS, names):
        ids = [i for i in feature_ids if i.split('::')[-1].split('[', 1)[0] == name]
        if dimension == 'backward-compatibility':
            status = 'executed-regression-manifest' if regression_ids else 'requires-regression-validation'
        else:
            status = 'mapped-test-present' if name in tests else 'review-gap'
        rows.append({'dimension': dimension, 'test_function': name, 'status': status, 'actual_feature_nodeids': ids,
                     'required_regression_count': len(regression_ids) if dimension == 'backward-compatibility' else None})
    return {'schema': 1, 'symbol': candidate['symbol'], 'test_source_sha256': hashlib.sha256(source.encode()).hexdigest(),
            'dimensions': rows, 'test_functions': sorted(tests),
            'assertions': sum(isinstance(n, ast.Assert) for n in ast.walk(tree)), 'private_attribute_accesses': private,
            'review': ('Assertions exercise public outputs, errors, public formatter state and actual CliRunner integration. Exact whitespace and diagnostics are required only where specified. Internal implementation strategy is not prescribed.' if candidate['families'][0] in MAP else
                       'Open-ended family: no curated coverage mapping exists. Inspect the frozen contract and independent tests; static counts and successful execution do not establish exhaustive behavioral coverage.'),
            'limitations': ['Mapped examples are not proof of exhaustive behavioral coverage.', 'KeyboardInterrupt is inherited through prompt but not directly simulated by these black-box tests.',
                           'Backward compatibility requires genuine upstream regression execution, not source inspection.']}


def additional_tests(family):
    return {
      'records': '''
@pytest.mark.parametrize("start,expected", [(-1, "-1: a\\n0: b\\n"), (0, "0: a\\n1: b\\n"), (1, "1: a\\n2: b\\n")])
def test_numbering_boundaries(start, expected):
    fn = api()
    output = io.StringIO()
    assert fn(["a", "", "b"], numbered=True, skip_empty=True, start=start, file=output) == 2
    assert output.getvalue() == expected
''',
      'prefix-command': '''
@pytest.mark.parametrize("minimum", [1, 2, 3])
def test_minimum_boundary(minimum):
    root = api()("tool", min_prefix=minimum)
    command = click.Command("launch")
    root.add_command(command)
    ctx = click.Context(root)
    assert root.get_command(ctx, "launch"[:minimum-1]) is None
    assert root.get_command(ctx, "launch"[:minimum]) is command
''',
      'token-confirm': '''
def test_exhaustion_and_combined_normalization():
    result, received = run(" GO ", "bad\\nwrong\\nGO\\n", attempts=2, strip=True)
    assert result.exit_code == 0 and received == [False]
    assert result.output.count("Confirm: ") == 2
    result, received = run(" STRASSE ", " Straße \\n", strip=True, case_sensitive=False)
    assert result.exit_code == 0 and received == [True]
''',
      'output-assertion': '''
def test_normalize_expected_empty_lines():
    fn = api()
    result = result_for(["a", " "])
    expected = ["", "a", "", " ", ""]
    assert fn(result, iter(expected), mode="exact", skip_empty=True) is None
    assert expected == ["", "a", "", " ", ""]
    with pytest.raises(AssertionError):
        fn(result, ["a"], mode="exact", skip_empty=True)
''',
    }.get(family, '')
