# RAG citation checker

A dependency-free Python check for structured citations in retrieval-augmented generation (RAG). It flags claims with no citation, citations to passages outside the retrieval snapshot, changed passage text, invalid offsets, and quotes that are short or do not match the source exactly.

## Try it

```sh
PYTHONPATH=src python -m citecheck examples/library.json
PYTHONPATH=src:eval python -m unittest discover -s tests -v
PYTHONPATH=src python eval/benchmark.py --check
```

The bundle is a JSON object with `passages` (`id`, `text`) and `claims` (`id`, `text`, `citations`). A citation carries the `passage_id`, `sha256` of the full passage in UTF-8, the exact `quote`, and a half-open `[start, end)` span measured in Python Unicode code points, not UTF-8 bytes. The program prints a claim-by-claim report with issue codes and exits 1 if any claim fails the checks. Invalid bundle structure exits 2. The default minimum quote length is 24 characters after trimming leading and trailing whitespace.

## What the tests show

On ten hand-written cases, the citation-presence baseline classified 3/10 correctly for citation integrity. The checker classified 10/10 correctly. Cases include a stale passage hash, shifted offsets, a fabricated quote, and a missing citation. These fixtures exercise the rules; they do not measure accuracy on real model output.

**A correct citation can still back the wrong answer.** A test changes the opening time in the claim to noon without changing its real quote, which says nine. Both checks let that answer through. The tool checks that the quote is intact, not that the quote entails the claim, nor that the passage is reliable or authentic. Supply the retrieval snapshot from a trusted application path: hashes here match snapshots, not identities. This also checks only the claims included in the bundle; it does not find claims omitted from it.

Built with AI assistance.
