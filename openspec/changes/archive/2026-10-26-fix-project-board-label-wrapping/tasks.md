## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Reproduce and diagnose

- [x] 1.1 Add a Project Detail fixture with a long, unbroken planned-board
  label and preserve the current sequence, status, and action controls
- [x] 1.2 Confirm the board-details flex child cannot shrink and the label has
  no supported wrapping behavior

## 2. Restore behavior

- [x] 2.1 Constrain the board-details column and apply wrapping utilities to
  the board label without truncating or changing its accessible text
- [x] 2.2 Preserve the existing board metadata, status badge, ordering
  controls, Log print link, and Delete action

## 3. Add regression coverage

- [x] 3.1 Extend `ProjectDetail.test.tsx` to assert the long-label wrapping
  contract and presence of the existing controls

## 4. Validate

- [x] 4.1 Run the focused Project Detail Vitest tests, frontend type-check,
  lint, and formatting check
- [x] 4.2 Manually verify long and short labels at constrained and normal
  viewport widths
- [x] 4.3 Run `openspec schema validate bug-fix` and confirm
  `openspec status --change fix-project-board-label-wrapping` reports every
  artifact complete

## 5. Deliver

- [x] 5.1 Commit and push the isolated worktree branch
- [x] 5.2 Open or update a pull request targeting `dev`
