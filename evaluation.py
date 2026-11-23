"""Run independent classroom examples without opening an account database."""
import argparse
import html
import json
import re
import sys
from pathlib import Path

from insights import METHOD_VERSION, NOTICE, explain_analysis
from trends import analyze_samples

DEFAULT_DATASET = Path(__file__).resolve().parent / 'data' / 'evaluation_cases.json'
COMPLETE_FIELDS = {'outcome', 'label', 'average_cents', 'average_relation',
                   'price_change_cents', 'percent_change', 'range_cents'}


def validate_dataset(data):
    """Validate expected answers separately from intentionally invalid samples."""
    if (not isinstance(data, dict) or set(data) != {'version', 'cases'}
            or not isinstance(data['version'], str) or not data['version']
            or not isinstance(data['cases'], list) or len(data['cases']) < 12):
        raise ValueError('Dataset needs a version and at least twelve cases.')
    ids = set()
    for case in data['cases']:
        if (not isinstance(case, dict) or set(case) != {'id', 'samples', 'expected'}
                or not isinstance(case['id'], str) or not case['id'] or case['id'] in ids
                or not isinstance(case['samples'], list) or not isinstance(case['expected'], dict)):
            raise ValueError('Each case needs a unique ID, samples and expected facts.')
        ids.add(case['id'])
        expected = case['expected']
        outcome = expected.get('outcome')
        fields = COMPLETE_FIELDS if outcome == 'complete' else {'outcome', 'count'} if outcome == 'incomplete' else {'outcome'}
        if outcome not in ('complete', 'incomplete', 'invalid') or set(expected) != fields:
            raise ValueError('Expected facts do not match the outcome type.')
        for key in fields & {'average_cents', 'price_change_cents', 'range_cents', 'count'}:
            if type(expected[key]) is not int:
                raise ValueError('Expected numeric facts must be integers, not booleans.')
        if outcome == 'incomplete' and not 0 <= expected['count'] < 5:
            raise ValueError('Incomplete counts must be from zero to four.')
        if outcome == 'complete' and (
                expected['label'] not in ('Rising', 'Falling', 'Flat', 'Mixed')
                or expected['average_relation'] not in ('above', 'below', 'equal to')
                or expected['average_cents'] <= 0 or expected['range_cents'] < 0
                or not isinstance(expected['percent_change'], str)
                or not re.fullmatch(r'[+-]?\d+\.\d{2}%', expected['percent_change'])):
            raise ValueError('Complete expected facts are malformed.')


def observe(samples):
    """Only input validation errors count as an intentionally rejected input."""
    try:
        facts = analyze_samples(samples)
    except ValueError:
        return {'outcome': 'invalid', 'validation_error': 'ValueError'}
    insight = explain_analysis(facts)
    return {'outcome': 'complete' if facts['label'] else 'incomplete',
            'count': facts['count'], 'label': facts['label'],
            'average_cents': facts['average_cents'], 'average_relation': facts['average_relation'],
            'price_change_cents': facts['price_change_cents'], 'percent_change': facts['percent_change'],
            'range_cents': insight['range_cents'], 'insight': insight}


def evaluate_dataset(data):
    """Return reproducible evidence; an exception is a failure, not a skip."""
    validate_dataset(data)
    results = []
    for case in data['cases']:
        try:
            actual = observe(case['samples'])
        except Exception as error:
            # Never copy exception messages into a distributable report.
            actual = {'outcome': 'unexpected-error', 'error_type': type(error).__name__}
        checks = [{'name': key, 'passed': actual.get(key) == expected,
                   'detail': 'matches' if actual.get(key) == expected else f"Expected {expected!r}; got {actual.get(key)!r}"}
                  for key, expected in case['expected'].items()]
        if 'insight' in actual:
            insight = actual['insight']
            text = ' '.join(value for value in insight.values() if isinstance(value, str))
            content_checks = {
                'educational_notice': insight.get('notice') == NOTICE,
                'word_limit': len(text.split()) <= 200,
                'reflection_question': insight.get('reflection', '').endswith('?'),
                'no_advice_phrases': not re.search(r'you should (buy|sell|hold)|guarantee[ds]?|price target|safe investment', text, re.I),
            }
            checks.extend({'name': name, 'passed': passed, 'detail': 'passes' if passed else 'Content check failed'}
                          for name, passed in content_checks.items())
        results.append({'id': case['id'], 'samples': case['samples'], 'expected': case['expected'],
                        'actual': actual, 'checks': checks, 'passed': all(check['passed'] for check in checks)})
    passed = sum(case['passed'] for case in results)
    return {'method_version': METHOD_VERSION, 'dataset_version': data['version'],
            'total': len(results), 'passed': passed, 'failed': len(results)-passed, 'cases': results}


def report_html(report):
    """Escape every dataset/output value before placing it in a report."""
    sections = []
    for case in report['cases']:
        sections.append('<section><h2>' + html.escape(case['id']) + (' · PASS' if case['passed'] else ' · FAIL') + '</h2>' +
                        ''.join('<h3>' + title + '</h3><pre>' + html.escape(json.dumps(case[key], indent=2)) + '</pre>'
                                for title, key in [('Inputs', 'samples'), ('Expected', 'expected'), ('Actual', 'actual'), ('Checks', 'checks')]) + '</section>')
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>TradeSim evaluation</title><style>body{font:18px/1.6 system-ui;max-width:960px;margin:auto;padding:24px;color:#12213a;background:#f5f8fc}'
            'section{border-top:2px solid #ccd6e8;margin-top:40px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}h1,h2{line-height:1.2}</style>'
            '<h1>TradeSim evaluation</h1><p>' + str(report['passed']) + '/' + str(report['total']) + ' scenarios passed.</p><p>Method: ' +
            html.escape(report['method_version']) + '<br>Dataset: ' + html.escape(report['dataset_version']) +
            '</p><p>Agreement with classroom rules and examples. This is not forecasting accuracy or evidence of investment skill. '
            'Phrase checks are limited checks of fixed templates, not a general AI safety guarantee.</p>' + ''.join(sections) + '</html>')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=DEFAULT_DATASET)
    parser.add_argument('--output-dir', type=Path, required=True, help='A fresh directory that does not exist yet')
    args = parser.parse_args(argv)
    try:
        report = evaluate_dataset(json.loads(args.dataset.read_text(encoding='utf-8')))
        # Exclusive creation also refuses symlinks, files and existing directories.
        try:
            args.output_dir.mkdir()
        except OSError:
            raise ValueError('Choose a fresh output directory with an existing parent.') from None
        with (args.output_dir / 'report.json').open('x', encoding='utf-8') as target:
            json.dump(report, target, indent=2)
        with (args.output_dir / 'report.html').open('x', encoding='utf-8') as target:
            target.write(report_html(report))
    except (ValueError, OSError):
        print('Evaluation could not run. Check the dataset and choose a fresh output directory with an existing parent.', file=sys.stderr)
        return 2
    print(f"{report['passed']}/{report['total']} scenarios passed; {report['failed']} failed.")
    return 1 if report['failed'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
