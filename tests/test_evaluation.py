"""Week 13: the evaluation must catch wrong answers, not merely run code."""
import copy
import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from helpers import PROJECT


def module():
    return importlib.import_module('evaluation')


def dataset():
    return json.loads((PROJECT / 'data/evaluation_cases.json').read_text())


def test_independent_dataset_passes_and_report_is_reproducible():
    data = dataset()
    before = copy.deepcopy(data)
    report = module().evaluate_dataset(data)
    assert data == before
    assert report == module().evaluate_dataset(data)
    assert report['total'] == 18 and report['passed'] == 18 and report['failed'] == 0
    assert report['dataset_version'] == 'classroom-cases-v1'
    assert report['method_version']
    assert all(case['checks'] and case['samples'] == data['cases'][i]['samples'] for i, case in enumerate(report['cases']))
    assert report['cases'][0]['actual']['insight']['summary'].startswith('Rising:')


def test_deliberate_wrong_expected_number_is_a_failure_with_details():
    data = dataset()
    data['cases'][0]['expected']['average_cents'] = 301
    report = module().evaluate_dataset(data)
    assert report['failed'] == 1 and report['passed'] == 17
    first = report['cases'][0]
    assert first['expected']['average_cents'] == 301
    assert first['actual']['average_cents'] == 300
    assert 'average_cents' in str(first['checks'])


@pytest.mark.parametrize('damage', ['missing-version','duplicate-id','missing-expected','too-few','wrong-outcome','boolean-number'])
def test_malformed_dataset_is_rejected(damage):
    data = dataset()
    if damage == 'missing-version': del data['version']
    elif damage == 'duplicate-id': data['cases'][1]['id'] = data['cases'][0]['id']
    elif damage == 'missing-expected': del data['cases'][0]['expected']
    elif damage == 'too-few': data['cases'] = []
    elif damage == 'wrong-outcome': data['cases'][0]['expected']['outcome'] = 'maybe'
    else: data['cases'][0]['expected']['average_cents'] = True
    with pytest.raises(ValueError): module().evaluate_dataset(data)


def test_unexpected_exception_does_not_count_as_valid_rejection(monkeypatch):
    evaluation = module()
    def broken(samples): raise RuntimeError('private diagnostic')
    monkeypatch.setattr(evaluation, 'analyze_samples', broken)
    report = evaluation.evaluate_dataset(dataset())
    assert report['failed'] == 18
    assert 'private diagnostic' not in json.dumps(report)


def test_explanation_advice_is_detected(monkeypatch):
    evaluation = module()
    original = evaluation.explain_analysis
    def unsafe(facts):
        result = original(facts)
        result['summary'] = 'You should buy this stock. Guaranteed profit.'
        return result
    monkeypatch.setattr(evaluation, 'explain_analysis', unsafe)
    report = evaluation.evaluate_dataset(dataset())
    assert report['failed'] == 14  # Four invalid inputs never reach the generator.


def run_cli(tmp_path, data, output):
    source = tmp_path / 'cases.json'
    source.write_text(json.dumps(data))
    return subprocess.run([sys.executable, str(PROJECT / 'evaluation.py'), '--dataset', str(source),
                           '--output-dir', str(output)], cwd=tmp_path, capture_output=True, text=True)


def test_cli_writes_escaped_reports_without_database(tmp_path):
    data = dataset()
    data['cases'][0]['id'] = '<script>bad()</script>'
    output = tmp_path / 'report'
    result = run_cli(tmp_path, data, output)
    assert result.returncode == 0, result.stderr
    saved = json.loads((output / 'report.json').read_text())
    html = (output / 'report.html').read_text()
    assert saved['passed'] == 18 and '18/18' in result.stdout
    assert '<script>bad()' not in html and '&lt;script&gt;' in html
    assert not (tmp_path / 'instance').exists()
    assert 'Rising:' in html and 'Expected' in html and 'Actual' in html


def test_cli_nonzero_for_mismatch_and_invalid_dataset(tmp_path):
    data = dataset()
    data['cases'][0]['expected']['label'] = 'Flat'
    assert run_cli(tmp_path, data, tmp_path/'failed').returncode == 1
    del data['version']
    assert run_cli(tmp_path, data, tmp_path/'invalid').returncode == 2
    assert not (tmp_path/'invalid').exists()


@pytest.mark.parametrize('kind', ['directory','file','symlink'])
def test_cli_never_overwrites_existing_output(tmp_path, kind):
    output = tmp_path / 'keep'
    if kind == 'directory': output.mkdir()
    elif kind == 'file': output.write_text('keep my database')
    else:
        target = tmp_path / 'target'
        target.mkdir()
        output.symlink_to(target, target_is_directory=True)
    result = run_cli(tmp_path, dataset(), output)
    assert result.returncode == 2
    assert 'fresh output directory' in result.stderr.lower()
    if kind == 'file': assert output.read_text() == 'keep my database'
    else: assert list(output.iterdir()) == []
