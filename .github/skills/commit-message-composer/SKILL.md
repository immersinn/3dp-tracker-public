---
name: commit-message-composer
description: Create well-formatted, deterministic commit messages using a structured approach that avoids shell escaping issues and ensures consistent messaging.
argument-hint: "commit summary or --interactive"
---

# Commit Message Composer

Use this skill to reliably create well-formatted commit messages without shell escaping issues.

## The Problem

Typing complex multi-line commit messages directly in `git commit -m "..."` often fails due to:
- Shell quote escaping issues
- Special character handling
- Line break formatting
- Multiple attempts needed

## The Solution

Use one of three reliable patterns (in order of preference):

### Pattern 1: Commit Message File (Recommended)

```bash
cat > /tmp/commit_msg.txt << 'EOF'
Brief summary of changes (50 chars max)

- Detail 1 about what changed
- Detail 2 about what changed
- Impact or status note
EOF

git commit -F /tmp/commit_msg.txt
rm /tmp/commit_msg.txt
```

### Pattern 2: Stdin Pipeline

```bash
cat << 'EOF' | git commit -F -
Brief summary of changes

- Detail 1 about what changed
- Detail 2 about what changed
EOF
```

### Pattern 3: Interactive Editor

```bash
git config --global core.editor "nano"
git commit
```

## Commit Message Format

```
<Brief summary (50 chars max)>

<Optional detailed explanation (wrap at 72 chars)>

- Change 1
- Change 2
- Change 3
```

### Rules

1. **First line**: 50 characters max, imperative mood ("Add", "Fix", "Update")
2. **Blank line**: Always separate summary from body
3. **Body**: Wrapped at 72 characters, explain *what* and *why*
4. **Bullets**: Use for multiple related changes
5. **Issue tags**: Include `[gh: #<issue>]` when relevant

## Common Patterns by Change Type

### Bug Fix
```
Fix <what is broken>

<Root cause explanation>
<Solution approach>
```

### Feature Addition
```
Add <feature name>

<Description of what it does>

- Implementation detail 1
- Implementation detail 2
```

### Refactoring
```
Refactor <module/system>

<Reason for refactor>

- Old pattern → new pattern
- Moved X from Y to Z
```

### Documentation / Content
```
Update <section or doc>

<What changed and why>

- Detail 1
- Detail 2
```

## Reliable Workflow

```bash
# 1. Stage your changes
git add <files>

# 2. Create commit message file
cat > /tmp/commit_msg.txt << 'EOF'
<Your commit message here>

- Bullet 1
- Bullet 2
EOF

# 3. Review the message
cat /tmp/commit_msg.txt

# 4. Commit using file
git commit -F /tmp/commit_msg.txt

# 5. Verify commit
git log -1

# 6. Clean up
rm /tmp/commit_msg.txt
```

## Amending Commits

```bash
cat > /tmp/commit_msg.txt << 'EOF'
Corrected commit message

- Updated bullet
EOF
git commit --amend -F /tmp/commit_msg.txt
rm /tmp/commit_msg.txt
```

## Troubleshooting

**"fatal: could not read commit message"**
- Check file path is correct and file has content
- Try Pattern 2 (stdin) instead

**Multi-line message not working**
- Always use `<<` heredoc syntax, not `echo -e`
- Ensure blank line between summary and body
