# Handover: the release candidate and the imas-codex pin bump

## Release candidate

The next candidate after `v0.12.0rc5` is `v0.12.0rc6`, computed by the
repository's release command from the tag it detects:

```
state: {'state': 'rc', 'tag': 'v0.12.0rc5', 'major': 0, 'minor': 12, 'patch': 0, 'rc': 5}
next: ('v0.12.0rc6', '0.12.0rc6')
```

The command the coordinator runs from a writable primary checkout, once the
lead approves the tag:

```bash
standard-names release -m "Vocabulary for the flagged standard names: four element loci, a photoelectron subject and four qualifiers"
```

That command creates `v0.12.0rc6` on the primary branch and pushes it to
`origin`, which starts the publish workflow. The release notes for the
candidate are `release-notes-body.md` beside this file; apply them after the
release exists:

```bash
gh release view v0.12.0rc6 --repo Simon-McIntosh/IMAS-Standard-Names --json body --jq .body > /tmp/v0.12.0rc6-body.md
docs/evidence/fragments/vocabulary-for-the-flagged-remainder/release-notes-check.py /tmp/v0.12.0rc6-body.md   # expect: release_notes_check: PASS
```

## Verification that the published package carries the nine tokens

```bash
gh release download v0.12.0rc6 --repo Simon-McIntosh/IMAS-Standard-Names -p '*py3-none-any.whl' -D /tmp/rc6
python -m venv /tmp/rc6/venv && /tmp/rc6/venv/bin/pip install /tmp/rc6/*.whl
mkdir -p /tmp/rc6/repo/tests/grammar /tmp/rc6/repo/docs/evidence/vocabulary-for-current-gaps /tmp/rc6/repo/docs/evidence/vocabulary-for-the-flagged-remainder
cp tests/grammar/test_released_token_manifest.py tests/grammar/test_dd_gap_vocabulary.py /tmp/rc6/repo/tests/grammar/
cp docs/evidence/vocabulary-for-current-gaps/decisions.json /tmp/rc6/repo/docs/evidence/vocabulary-for-current-gaps/
cp docs/evidence/vocabulary-for-the-flagged-remainder/decisions.json /tmp/rc6/repo/docs/evidence/vocabulary-for-the-flagged-remainder/
cd /tmp/rc6/repo && PYTHONPATH=/tmp/rc6/venv/lib/python3.13/site-packages python -m pytest -p no:cacheprovider tests/grammar/test_released_token_manifest.py -q
```

Expect `56 passed`, the same count this node measures against its own tree.
Run from a Python that can import `pytest`; the scratch venv itself need not
carry it.

## Pin bump and regeneration in imas-codex

The candidate adds nine tokens: four element loci, one subject and four
qualifiers, carrying twenty named spellings from the settlement record. Once
the candidate is published, imas-codex pins it and regenerates the affected
names under its `names-follow-the-rules` §14:

| segment | token | names that needed it |
|---------|-------|----------------------|
| locus | `poloidal_field_coil_element` | 6 |
| locus | `toroidal_field_coil_element` | 2 |
| locus | `correction_coil_element` | 2 |
| locus | `cryostat_element` | 3 |
| subject | `photoelectron` | 3 |
| qualifier | `apparent` | 1 |
| qualifier | `thermodynamic` | 1 |
| qualifier | `mechanical` | 1 |
| qualifier | `open` | 1 |

Two of the record's spellings do not survive canonical order and are rewritten
by the grammar's composition rules: `bremsstrahlung_photoelectron_rate` is
rendered `photoelectron_bremsstrahlung_rate`, and
`spectral_photoelectron_rate_of_spectrometer_channel` is rendered
`photoelectron_spectral_rate_of_spectrometer_channel`. A regeneration that
stores the record's word order will not round-trip; the composition rules are
the authority.