# C05 — C to D, phase one

Approved choices: SQLite stores max(A,B,C,D); JSON retains all raw evidence;
save new unreviewed submissions only; use the demo key for smoke testing.
No recognition, template, grading or D schema changes.

`database/{__init__.py,db.py,repository.py,schema}` are byte-for-byte copies
from `archive/external/ThanhVien_D_Project_Package.zip`. Do not use D's default database path:
construct `OMRRepository(explicit_db_path)`.

## API for Member A

Call `core.db_adapter.save_new_submission(repository, recognitions, grade,
metadata, template=template, config=config, answer_key=answer_key,
alignment_ok=verified_alignment, archive_dir=archive_directory)`.

Metadata requires nonblank strings: `submission_id`, `exam_code`, `source_image`,
`template_id`, `template_version`, `key_version`. `student_code` is optional.
IDs and versions must come from A's actual submission and selected key.
The API does not read or populate D's exam_keys table in this phase.

Pass original seven-field machine records, not manually corrected records.
The adapter recomputes recognition from ratios and grading from the supplied key
and configuration, checks the supplied grade, and rejects inconsistencies.
It requires 20 questions and a 10-point scale. UNCERTAIN remains WRONG with
`is_correct=False`, zero points; needs_review does not block saving.
The caller must verify orientation, template identity and that both images
belong to the submission. The boolean flag cannot establish those facts.

Returns `submission` (D's readback) and an absolute `archive_path`.
The JSON contains metadata, full template/config, demo or selected key, all four
ratios, margin, marked choices, raw statuses, grade and database payload.
D's readback omits template/key versions although SQLite stores them.

## Persistence and failures

Duplicate submission IDs are rejected; D also protects the ID in its transaction.
Archive filenames are random UUIDs, independent of caller IDs. Archive JSON is
written before the database call, so archive-write failure prevents a DB save.
Database and filesystem are not a shared transaction: a failed database call
leaves attempt evidence, with the path in the exception. An archive alone is
not proof of commit; query D by submission_id. If D commits but readback fails,
check the existing row before retrying. Keep the returned archive path with A's
submission context; metadata inside each JSON also permits lookup by ID.
Do not delete archives simply because A did not receive a success response.

There is no review update/history support here. Preserve the raw archive and
use C's review functions separately until a D update/history contract is approved.
This does not claim end-to-end integration with Member A or real-paper accuracy.

## Verification

Run `python -m scripts.demo_database` for the known B blank fixture → C → D
round-trip using the demo key and temporary SQLite/JSON, automatically removed.
Run `python -m pytest tests/test_db_adapter.py -q` for mixed states, score/version
round-trip, invalid input, duplicates and persistence failures.
