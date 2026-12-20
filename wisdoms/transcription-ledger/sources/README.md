# Frozen sources for the inter#61 transcription ledgers

These are the eight source documents as they stood when the transcription was verified
(inter#61 AC2, notary VERIFIED-WITH-CAVEAT on all eight). `verify_ledgers.py` reads them from
here, because the originals have been retired to pointer indexes (inter#61 AC3).

- The five inter docs are copies of `best-practices/<name>` at inter `bb6061c`.
- The three coding guides (`go`, `python`, `lean`) are copies of the workspace guides of the same
  date (they live outside this repository).

**One disclosed redaction.** `code-review-best-practices.md` lines 270–271 named two memory files
under a Claude Code project directory whose name encodes a host path. That path is replaced by
`<workspace-project-slug>`; nothing else differs from `bb6061c`. Those two lines are memory
pointers, already out of the transcription's scope (ledger item E2), so no ledger check depends
on them.
