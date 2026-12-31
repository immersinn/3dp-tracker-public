## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Reproduce and diagnose

- [x] 1.1 Add a focused failing Print Log assertion showing that two
  same-label spools with distinct `meta.spool_index` values render identical
  dropdown options.
- [x] 1.2 Confirm the archived design and completed task 4.6 define metadata
  as the canonical index and `{label} #{spool_index}` as UI-only display.

## 2. Restore behavior

- [x] 2.1 Add a small Print Log display formatter that appends `#N` when
  `meta.spool_index` is a valid integer and otherwise returns the stored label.
- [x] 2.2 Use the formatter for every spool selector row, including a newly
  created inline spool after the existing server reload.
- [x] 2.3 Do not modify API creation, CLI backfill, stored labels, or metadata.

## 3. Add regression coverage

- [x] 3.1 In `tools/print-lineage-ui/src/pages/PrintLog.test.tsx`, verify
  same-label indexed spools render distinct `#1`/`#2` options in every row.
- [x] 3.2 Verify an inline-created spool renders its server-assigned index
  after reload and an unindexed legacy spool renders no invented suffix.

## 4. Validate

- [x] 4.1 Run the focused Print Log Vitest file, frontend type-check, lint, and
  formatting check.
- [x] 4.2 Run `openspec schema validate bug-fix`, then confirm this change is
  complete with `openspec status --change fix-filament-spool-numbered-labels`
  and retrieve its proposal/tasks instructions with `--schema bug-fix`.
- [x] 4.3 Record that `openspec validate fix-filament-spool-numbered-labels
  --strict --no-interactive` is legacy spec-delta validation, is expected to
  reject this no-delta schema, and must not be satisfied with fake deltas;
  archive the completed defect with `openspec archive
  fix-filament-spool-numbered-labels --skip-specs --yes`.

Validation notes:
- Focused tests, type-check, lint, and scoped formatting checks pass. The
  repository-wide formatting check reports unrelated existing files.
- Legacy `openspec validate` rejected the intentionally no-delta change as
  expected; schema validation and artifact status passed before archival.

## 5. Deliver

- [x] 5.1 Commit and push the isolated worktree branch.
- [x] 5.2 Open or update a pull request targeting `dev`.
