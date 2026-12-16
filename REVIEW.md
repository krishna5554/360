# Review checklist (used by the reviewer agent and humans)

## Correctness
- [ ] Expected results in `docs/r1-test-cases.md` still hold; `bash scripts/test.sh` is green.
- [ ] Counts in upload summaries add up (rows = new + updated + unchanged + skipped, or the documented equivalent).
- [ ] Dates parse in the formats we accept (`tabular.parse_date`), and a bad date gives a clear reason.

## Access
- [ ] Every new write route has `require_roles(...)`; read routes that expose money check roles too.
- [ ] The UI hides actions the role cannot do (`can()` in `auth.jsx`), but the API is the real guard.
- [ ] Sign-off checks the user's **title**, not just the role.

## Data safety
- [ ] A refused upload saves nothing (the router rolls back).
- [ ] Re-uploading the same file changes nothing.
- [ ] Locked (signed-off) months cannot change through uploads or remapping.
- [ ] Every mutation writes an audit row with who, what and the key counts.
- [ ] No real client data, secrets or `.db` files in the diff.

## UI
- [ ] Results and errors stay on screen until the user closes them.
- [ ] After a mutation the screen shows the new state (Bug 1: no stale panels).
- [ ] Empty, loading and error states exist for each table.
- [ ] Text is plain English; buttons say what they do.

## Verdict
Report blockers and majors with file:line and a fix. Approve only when none remain.
