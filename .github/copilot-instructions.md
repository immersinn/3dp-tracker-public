# AI Assistant Instructions — 3dp-tracker

## Project Overview

Graph-oriented lineage tracker for 3D printing workflows. Tracks the full
artifact chain from source links and CAD files through sliced plates, gcode,
and actual print records. Includes a file scanner, SQLite graph database,
FastAPI backend, and React/Vite frontend.

## Repository Structure

```
3dp-tracker/
├── .github/
│   ├── copilot-instructions.md   # This file
│   ├── prompts/                  # Reusable AI prompt files
│   ├── skills/                   # Custom AI skills (SKILL.md per skill)
│   ├── ISSUE_TEMPLATE/           # GitHub issue templates
│   ├── actions/setup-python-uv/  # Reusable GHA action
│   └── workflows/                # GitHub Actions CI/CD
├── openspec/                     # OpenSpec specs and change proposals
│   ├── AGENTS.md                 # OpenSpec workflow instructions
│   ├── project.md                # Project context for OpenSpec
│   ├── changes/                  # Active change proposals
│   └── specs/                    # Finalized capability specs
├── tools/                        # Python backend
│   └── print-lineage/            # FastAPI app + lineage package
├── frontend/                     # React + TypeScript + Vite
├── skills/                       # Agent skills and protocols
├── docs/                         # Design docs, ADRs, notes
└── data/                         # Gitignored — actual print files
    └── 3d-printer-learn/         # Working file library (symlink)
```

## OpenSpec Workflow

This project uses OpenSpec for spec-driven development. Always check
`openspec/AGENTS.md` before creating proposals or implementing changes.

Key commands:
```bash
openspec list                                        # active changes
openspec list --specs                                # finalized specs
openspec show <change-id>                            # view a change
openspec validate <id> --strict --no-interactive     # validate
```

Use `.github/skills/openspec-change-orchestrator/` for proposal → implement →
archive orchestration. Use `.github/prompts/` for prompt-file workflows.

## Code Style and Conventions

### Python
- Python 3.11+, `uv` for dependency management
- Package root: `tools/print-lineage/`
- Formatting: Ruff (line-length 88), type hints throughout
- Tests: pytest, live in `tools/print-lineage/tests/`

### Frontend
- React 18 + TypeScript + Vite
- Root: `frontend/`
- Graph viz: react-flow
- Style: Tailwind CSS

### Data layer
- SQLite + FTS5 for persistence
- networkx DiGraph for in-memory traversal
- All node metadata stored as JSON blobs

## Git Workflow

**IMPORTANT: Never commit directly to `dev` or `main` branches locally.**
**MANDATORY: All new features must use a git worktree on a `copilot/*` or
`feature/*` branch, then pushed and opened as a PR targeting `dev`.**

### Branch Strategy
- `main` = stable baseline — do not push directly
- `dev` = integration branch — changes come via PRs only
- `feature/*` = human-led feature branches
- `copilot/*` = AI-assisted working branches

### For All New Feature Work

1. Create a git worktree:
   ```bash
   git worktree add -b copilot/<branch-name> ../<worktree-dir> origin/dev
   cd ../<worktree-dir>
   ```
2. Make all changes in the worktree — never in the main checkout.
3. Commit:
   ```
   <type>: <short summary>

   - Detail 1
   - Detail 2

   Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
   ```
4. Push and open PR targeting `dev`:
   ```bash
   git push origin copilot/<branch-name>
   gh pr create --base dev --title "..." --body "..."
   ```

### Required delivery gate
Before feature work is complete:
1. Changes are in a worktree branch (`copilot/*` or `feature/*`)
2. Branch is pushed to remote
3. PR to `dev` is created

## Data Directory

`data/` is gitignored — never commit binary print files (gcode, STL, 3mf,
photos). `data/3d-printer-learn/` is the working file library. Back up `data/`
with Time Machine or rsync; a scheduled backup task is planned.
