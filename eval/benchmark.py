"""Compare citation integrity with a citation-presence baseline."""
from copy import deepcopy
import json
import sys
from pathlib import Path

from citecheck import audit, digest


def example():
    source = '📚 The library opens at nine on Saturdays. It closes in the evening.'
    quote = 'The library opens at nine on Saturdays.'
    start = source.index(quote)
    return {'passages': [{'id': 'hours-v1', 'text': source}], 'claims': [
        {'id': 'opening', 'text': 'The library opens at 9 on Saturday.', 'citations': [
            {'passage_id': 'hours-v1', 'quote': quote, 'sha256': digest(source),
             'start': start, 'end': start + len(quote)}]}]}


def fixtures():
    base = example()
    yield 'valid', True, True, base
    for name, change in (
        ('unknown_passage', {'passage_id': 'unretrieved'}),
        ('stale_snapshot', {'sha256': '0' * 64}),
        ('invalid_span', {'end': 1000}),
        ('shifted_offset', {'start': 3}),
        ('quote_mismatch', {'quote': 'The library opens at ten on Saturdays.'}),
        ('short_quote', {'quote': 'The library', 'end': 13}),
        ('malformed_citation', {'start': True}),
    ):
        bundle = deepcopy(base)
        bundle['claims'][0]['citations'][0].update(change)
        yield name, False, False, bundle
    bundle = deepcopy(base)
    bundle['claims'][0]['citations'] = []
    yield 'missing', False, False, bundle
    bundle = deepcopy(base)
    bundle['claims'][0]['text'] = 'The library opens at noon on Saturdays.'
    yield 'intact_but_contradictory', True, False, bundle


def result():
    rows = []
    for name, intact, supports, bundle in fixtures():
        rows.append({'case': name, 'intact': intact, 'supports': supports,
                     'presence_allows': all(c['citations'] for c in bundle['claims']),
                     'checker_allows': audit(bundle)['ok']})
    return {'cases': rows, 'integrity_accuracy': {
        key: sum(row[key] == row['intact'] for row in rows)
        for key in ('presence_allows', 'checker_allows')},
        'unsupported_that_passed_integrity': [row['case'] for row in rows
                                                if row['checker_allows'] and not row['supports']]}


if __name__ == '__main__':
    path = Path(__file__).resolve().parents[1] / 'results' / 'benchmark.json'
    current = json.dumps(result(), indent=2) + '\n'
    if '--check' in sys.argv:
        if path.read_text() != current:
            raise SystemExit('Benchmark differs from committed snapshot')
    else:
        path.write_text(current)
    print(current, end='')
