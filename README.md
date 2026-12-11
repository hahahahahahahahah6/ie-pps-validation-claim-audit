# Irish identity number claim audit

This tool compares selected documentation statements with static Python call evidence. It does not execute the inspected project or establish whether a number belongs to a real person. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m ie_pps_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to the supported library and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended number. Review findings manually.

Example statements and finding identifiers:

```text
validate pps number
no pps validation
documented-ie-pps-validation-claim-false
documented-no-ie-pps-validation-claim-false
```

`--ignore` suppresses comma-separated identifiers and may be repeated. `--fail-on` takes comma-separated identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

For python-stdnum 2.2, the canonical shape is seven digits, a check letter A–W, and an optional second letter A, B, H, W, T, or X. Shape errors precede checksum errors. The second letter A, B, or H participates in the checksum; W, T, or X is ignored. Compact removes spaces and hyphens and uppercases the result. The module exposes `validate`, `is_valid`, `compact`, and `clean`, but no `format` or `calc_check_digit`. This scanner does not reimplement it.

Run tests with `python3 -m unittest discover -s tests -v`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
