import unittest
from copy import deepcopy

from citecheck import audit
from benchmark import example, fixtures


class AuditTests(unittest.TestCase):
    def test_all_integrity_fixtures(self):
        for name, expected, _, bundle in fixtures():
            with self.subTest(name=name):
                self.assertEqual(audit(bundle)['ok'], expected)

    def test_reports_each_invalid_citation(self):
        b = example()
        b['claims'][0]['citations'] += [None, {}]
        self.assertEqual(audit(b)['issues'], {'malformed_citation': 2})

    def test_requires_every_claim(self):
        b = example()
        b['claims'].append({'id': 'closing', 'text': 'Evening closing', 'citations': []})
        self.assertEqual([x['ok'] for x in audit(b)['claims']], [True, False])

    def test_snapshot_changes(self):
        b = example()
        b['passages'][0]['text'] += ' Amended.'
        self.assertEqual(audit(b)['issues'], {'stale_snapshot': 1})

    def test_duplicate_claim_and_passage_ids(self):
        for key in ('claims', 'passages'):
            b = example()
            b[key].append(deepcopy(b[key][0]))
            with self.assertRaises(ValueError):
                audit(b)

    def test_empty_claim_list_fails_closed(self):
        self.assertFalse(audit({'claims': [], 'passages': []})['ok'])

    def test_reviews_integrity_not_entailment(self):
        b = example()
        b['claims'][0]['text'] = 'The library never opens.'
        self.assertTrue(audit(b)['ok'])
