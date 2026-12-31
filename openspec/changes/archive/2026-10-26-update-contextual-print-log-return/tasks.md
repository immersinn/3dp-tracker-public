## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Preserve contextual navigation state

- [x] 1.1 Trace the Project Detail `plannedBoardId` entry path and retain the
  owning `project_id` only from resolved PlannedBoard context
- [x] 1.2 Keep a missing project id as an explicit no-return-target state; do
  not introduce a caller-controlled URL or `returnTo` query parameter

## 2. Add post-create navigation

- [x] 2.1 After all node and association writes for a successful new
  contextual Print complete, navigate to `/projects/<project_id>`
- [x] 2.2 Preserve non-navigation for failed contextual saves, generic
  creation, and every edit path without changing mutation ordering

## 3. Add automated coverage

- [x] 3.1 Add routed Print Log coverage proving contextual creation navigates
  only after every required mutation succeeds
- [x] 3.2 Verify a rejected contextual create retains the form and does not
  navigate
- [x] 3.3 Verify generic creation, planned/ad-hoc edits, and missing project
  context remain in Print Log

## 4. Validate

- [x] 4.1 Run the focused Print Log Vitest file, frontend type-check, lint, and
  formatting check
- [x] 4.2 Run
  `openspec validate update-contextual-print-log-return --strict --no-interactive`

## 5. Deliver

- [x] 5.1 Commit and push the isolated worktree branch
- [x] 5.2 Open or update a pull request targeting `dev`
