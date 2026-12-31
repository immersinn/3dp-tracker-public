# Publication path cleanup

Remove machine-specific home paths from tracked files before publication.
Use checkout-relative paths for repository files and an optional host-only
`APPGRAPH_EXTERNAL_REPO` setting for the external checkout. Keep AppGraph
cache references repo-relative; the generated evidence remains ignored.

## Delivery checklist

- [x] Compare `dev`, `copilot/add-appgraph-foundation`, and `main`; start
  the cleanup from `dev` in an isolated worktree.
- [x] Replace hardcoded paths in shared commands and notes, and untrack
  machine-local assistant settings without deleting the local copy.
- [x] Add the optional setting to the root `.env.example`; do not place it in
  Docker's `tools/.env` or commit a populated `.env`.
- [ ] Verify the `dev` candidate has no audited home paths; open and merge
  the cleanup PR into `dev`.
- [ ] Merge updated `dev` into `copilot/add-appgraph-foundation`, sanitize
  the remaining AppGraph-only references, and verify the integrated tree.
- [ ] Verify whether `main` is affected. Promote `dev` through a PR only if
  `main` needs the fix.

Email metadata is out of scope. This cleanup does not rewrite Git history:
older refs and commits can still expose the original paths. Before making a
repository public, decide whether to publish a sanitized snapshot or remove
historical exposures separately, then scan what will be published.
