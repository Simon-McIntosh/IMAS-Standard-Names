# The packaged registries are parsed once per process

## Goal

Selecting a name's conventions, or any other read of the packaged vocabulary
registries, parses each registry file at most once per process for a given
registry directory.

## Why

`imas_standard_names.grammar.terms.select_conventions` calls
`load_conventions`, which reaches `load_notation`, `_known_grammar_tokens`
and `load_locus_registry`. Each re-parses its YAML through `_load_yaml` on
every call, and nothing in `grammar/vocab_loaders.py` caches (checked at
v0.12.0rc3 and v0.12.0rc4). A consumer that selects conventions for many
names pays a full registry parse per name. Measured in imas-codex at
`f16917e2f`: one test that renders every species family member takes over
60 s under `pytest -n 8`, and the thread dump at the timeout sits in
`yaml/scanner.py` beneath `load_locus_registry`. imas-codex's composer makes
the same call once per name on every standard-name run.

## Done when

- Within one process, repeated calls of each public `load_*` registry
  function with the same directory argument read its files from disk at most
  once. A focused test counts the reads through `_load_yaml` and asserts it.
- A caller that mutates a returned registry or model cannot change what a
  later call returns. A focused test mutates a returned value and reads
  again.
- A call with a different `directory` argument still reads that directory,
  so tests and tools that point a loader at a temporary registry see their
  own files.
- Negative control: the read-count test fails at the base revision.
- The repository's test suite adds no failure against base, run serially (the
  suite does not support `-n`) on `all_debug` and captured whole to one log
  per arm, with the revision on the first line and `EXIT=` on the last.
  `test_remote_url` fails in archive trees that carry no `.git`; report it
  and do not count it.
- `select_conventions` over the same 200 names is timed at base and head in
  one process, and both times are reported.
- `ruff check` and `ruff format --check` are clean on every Python path
  changed.

## Scope

- Write paths: `imas_standard_names/grammar/vocab_loaders.py`, any other
  module under `imas_standard_names/grammar/` that holds a registry loader,
  and one new focused test file under `tests/grammar/`.
- No change to any registry file, vocabulary token or public signature.
- No release is cut by this node. The coordinator cuts the next release
  candidate after it lands, and imas-codex bumps its pin separately.
