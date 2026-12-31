## 0. Start
- [x] 0.1 Check out change and mark as in progress

## 1. Skill definition
- [x] 1.1 Create `.github/skills/rubber-duck/SKILL.md` with standard skill
        frontmatter (`name`, `description`, optional `argument-hint`)
- [x] 1.2 Define the skill goal as reviewing the current task against the
        initial request, work completed, and current repo state
- [x] 1.3 Instruct the caller to use a model family different from the current
        active model family for the review pass

## 2. Gap review workflow
- [x] 2.1 Document how to package review context for the alternate-model pass:
        initial request, summary of work done, touched files/current state, and
        known assumptions
- [x] 2.2 Instruct the reviewer to identify missed steps, misalignments, and
        gaps relative to the request and current state
- [x] 2.3 Define disposition rules:
        - fix simple, low-risk gaps immediately when feasible
        - escalate significant gaps to the user with summary, proposed fix,
          and requested input when needed

## 3. Output contract
- [x] 3.1 Require the final user-facing assessment to be rendered as a markdown
        table
- [x] 3.2 Specify table content so each finding includes enough information to
        understand the gap, its severity/impact, disposition, and next step

## 4. Verification
- [x] 4.1 Review the skill text for alignment with existing repository skill
        conventions
- [x] 4.2 Confirm the skill does not assume unavailable tooling and clearly
        states when to escalate instead of making risky edits

## 5. PR
- [x] 5.1 Commit on `copilot/add-rubber-duck-skill`
- [x] 5.2 Push branch and open PR to `dev` (waived — local merge to `dev` per
        user instruction)
