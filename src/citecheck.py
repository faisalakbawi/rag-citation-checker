"""Check that structured RAG citations point to exact quotes in the retrieved snapshot."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def audit(bundle, *, min_quote=24):
    """Audit claim coverage and citation integrity, not factual entailment."""
    if type(min_quote) is not int or min_quote < 1:
        raise ValueError('min_quote must be a positive integer')
    if not isinstance(bundle, dict) or any(not isinstance(bundle.get(k), list)
                                           for k in ('passages', 'claims')):
        raise ValueError('expected lists for passages and claims')
    passages = {}
    for p in bundle['passages']:
        if (not isinstance(p, dict) or not isinstance(p.get('id'), str)
                or not p['id'] or not isinstance(p.get('text'), str)
                or p['id'] in passages):
            raise ValueError('passages require unique nonempty string IDs and string text')
        passages[p['id']] = p['text']
    rows = []
    seen = set()
    counts = Counter()
    for claim in bundle['claims']:
        if (not isinstance(claim, dict) or not isinstance(claim.get('id'), str)
                or not claim['id'] or claim['id'] in seen
                or not isinstance(claim.get('text'), str) or not claim['text'].strip()
                or not isinstance(claim.get('citations'), list)):
            raise ValueError('claims require unique IDs, nonempty text, and a citations list')
        seen.add(claim['id'])
        issues = []
        if not claim['citations']:
            issues.append({'code': 'missing_citation'})
        for index, citation in enumerate(claim['citations']):
            code = check(citation, passages, min_quote)
            if code:
                issues.append({'citation_index': index, 'code': code})
        counts.update(issue['code'] for issue in issues)
        rows.append({'id': claim['id'], 'ok': not issues, 'issues': issues})
    return {'ok': bool(rows) and all(row['ok'] for row in rows),
            'claims': rows, 'issues': dict(counts)}


def check(citation, passages, min_quote):
    if not isinstance(citation, dict):
        return 'malformed_citation'
    pid, sha, quote = (citation.get(k) for k in ('passage_id', 'sha256', 'quote'))
    start, end = citation.get('start'), citation.get('end')
    if (not all(isinstance(x, str) for x in (pid, sha, quote))
            or type(start) is not int or type(end) is not int):
        return 'malformed_citation'
    if pid not in passages:
        return 'unknown_passage'
    text = passages[pid]
    if digest(text) != sha:
        return 'stale_snapshot'
    if not 0 <= start < end <= len(text):
        return 'invalid_span'
    if len(quote.strip()) < min_quote:
        return 'quote_too_short'
    if text[start:end] != quote:
        return 'quote_mismatch'
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('bundle', type=Path)
    p.add_argument('--min-quote', type=int, default=24)
    args = p.parse_args()
    try:
        result = audit(json.loads(args.bundle.read_text(encoding='utf-8')), min_quote=args.min_quote)
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
