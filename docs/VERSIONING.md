# Contract Versioning Policy

## Two version numbers

1. **Protobuf package major** (`r360.evidence.v1`). This is the wire major. A change that
   any existing consumer could misread — removing or renumbering a field, changing a
   field type, repurposing a tag, redefining what an enum value means — requires a new
   package (`.v2`) that lives alongside `.v1` until consumers migrate (REQ-CON-009).
2. **Semantic contract version** (`VERSION`, e.g. `1.0.0-alpha.1`). Reported by every
   service on health and pinned by `r360-integration`. It moves for additive and
   editorial changes that stay wire-compatible.

## What is wire-compatible

Permitted without a package major bump:

- adding a new field with an unused tag number;
- adding a new message, enum value, or service method;
- adding a new `optional` field;
- comment and documentation edits.

Not permitted:

- reusing or renumbering a tag;
- changing a field type or cardinality;
- deleting a field without reserving its tag;
- redefining the meaning of an existing enum value.

## Freeze process

1. Draft schemas.
2. `make gen`.
3. C++ and Python round trips pass.
4. Tag `contracts/v1.0.0-alpha.1`.
5. Record the tag and the `proto/` tree hash in `r360-integration/versions/stack.lock`.
6. The next milestone begins; schemas are frozen for it unless an actual contradiction
   blocks continuation, in which case the blocker is documented rather than worked around.

## Golden fixtures

`tests/fixtures/golden/*.bin` are the approved wire bytes for the current contract
version. They are regenerated only by `make fixtures-write`, and only as a deliberate,
ADR-recorded act.

## Additive packages (ADR-0010)

`additive/` holds wire packages that are not part of the frozen five-package tree under `proto/`:
`r360.source.v1` and `r360.catalog.v1` (R360 data fabric, R360-DF-WP-003). Each has its own version and
digest in `additive/additive-contracts.lock`. They are not in `proto_tree_sha256`, not in `contracts.lock`
and not generated here; consumers vendor them byte for byte with the lock entry. The rules above apply to
each package on its own version.
