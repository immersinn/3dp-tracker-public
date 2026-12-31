#!/usr/bin/env bash
set -euo pipefail

readonly ACKNOWLEDGEMENT_FLAG="--acknowledge-live-provider"
readonly BACKEND_RELATIVE_PATH="tools/print-lineage"

usage() {
    cat <<'EOF'
Usage:
  run-ontology-agent-uat.sh deterministic
  run-ontology-agent-uat.sh live --env-file PATH --acknowledge-live-provider
  run-ontology-agent-uat.sh all --env-file PATH --acknowledge-live-provider
  run-ontology-agent-uat.sh --cleanup

Commands:
  deterministic  Build the uat image and run only deterministic ontology UAT.
  live           Build the uat image and run the credentialed provider smoke test.
  all            Build the uat image, then run deterministic UAT followed by live UAT.
  --cleanup      Remove only this worktree's branch-and-commit-tagged UAT image.

The live and all commands require an explicit Docker --env-file and the
acknowledgement flag because they can call a configured external provider.
EOF
}

fail() {
    printf 'error: %s\n' "$*" >&2
    exit 1
}

require_nonempty_env_file_key() {
    local env_file=$1
    local key=$2

    if ! awk -v key="$key" '
        index($0, key "=") == 1 {
            value = substr($0, length(key) + 2)
            sub(/\r$/, "", value)
            found = value !~ /^[[:space:]]*$/
        }
        END { exit found ? 0 : 1 }
    ' "$env_file"; then
        fail "$key must be set in the supplied env file"
    fi
}

read_provider() {
    local env_file=$1

    awk '
        index($0, "AGENT_PROVIDER=") == 1 {
            provider = substr($0, length("AGENT_PROVIDER=") + 1)
            sub(/\r$/, "", provider)
        }
        END {
            if (provider == "openai" || provider == "anthropic") {
                print provider
                exit 0
            }
            exit 1
        }
    ' "$env_file"
}

preflight_live_env_file() {
    local env_file=$1
    local provider
    local credential_key

    [[ -f "$env_file" ]] || fail "the supplied env file does not exist"
    provider=$(read_provider "$env_file") ||
        fail "AGENT_PROVIDER must be openai or anthropic in the supplied env file"
    require_nonempty_env_file_key "$env_file" "AGENT_MODEL"

    case "$provider" in
        openai) credential_key="OPENAI_API_KEY" ;;
        anthropic) credential_key="ANTHROPIC_API_KEY" ;;
    esac
    require_nonempty_env_file_key "$env_file" "$credential_key"
}

resolve_worktree() {
    worktree_root=$(git -C "$PWD" rev-parse --show-toplevel 2>/dev/null) ||
        fail "run this command from within the invoking Git worktree"
    backend_dir="$worktree_root/$BACKEND_RELATIVE_PATH"
    dockerfile="$backend_dir/Dockerfile"
    [[ -f "$dockerfile" ]] || fail "backend Dockerfile not found: $dockerfile"

    branch=$(git -C "$worktree_root" branch --show-current)
    [[ -n "$branch" ]] || fail "the invoking worktree is detached; check out a branch first"
    commit=$(git -C "$worktree_root" rev-parse HEAD)

    branch_tag=$(printf '%s' "$branch" | tr '[:upper:]' '[:lower:]' |
        tr -cs '[:alnum:]_.-' '-' | sed 's/^[.-]*//; s/-*$//' | cut -c1-80)
    [[ -n "$branch_tag" ]] || fail "could not derive a Docker tag from branch: $branch"
    image_tag="3dp-tracker-ontology-uat:${branch_tag}-${commit}"
}

require_uat_target() {
    if ! grep -Eq '^[[:space:]]*FROM[[:space:]][^[:space:]]+([[:space:]]+AS|[[:space:]]+as)[[:space:]]+uat([[:space:]]|$)' "$dockerfile"; then
        fail "backend Dockerfile does not define the required named 'uat' target"
    fi
}

build_uat_image() {
    docker build --target uat --tag "$image_tag" "$backend_dir"
}

run_deterministic() {
    docker run --rm "$image_tag"
}

run_live() {
    local env_file=$1

    docker run --rm --env-file "$env_file" -e RUN_LIVE_AGENT_TESTS=1 "$image_tag" \
        pytest tests/live/test_ontology_agent_live.py --no-cov -v
}

main() {
    local command=
    local env_file=
    local env_file_supplied=false
    local acknowledged=false

    if [[ $# -eq 0 || ${1:-} == "--help" || ${1:-} == "-h" ]]; then
        usage
        return 0
    fi

    command=$1
    shift
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --env-file)
                [[ $# -ge 2 ]] || fail "--env-file requires a path"
                [[ "$env_file_supplied" == false ]] ||
                    fail "--env-file may only be supplied once"
                env_file=$2
                env_file_supplied=true
                shift 2
                ;;
            "$ACKNOWLEDGEMENT_FLAG")
                [[ "$acknowledged" == false ]] ||
                    fail "$ACKNOWLEDGEMENT_FLAG may only be supplied once"
                acknowledged=true
                shift
                ;;
            *)
                fail "unknown argument: $1"
                ;;
        esac
    done

    case "$command" in
        deterministic)
            [[ -z "$env_file" ]] || fail "deterministic UAT does not accept --env-file"
            [[ "$acknowledged" == false ]] ||
                fail "deterministic UAT does not accept $ACKNOWLEDGEMENT_FLAG"
            ;;
        live|all)
            [[ -n "$env_file" ]] || fail "$command requires --env-file PATH"
            [[ "$acknowledged" == true ]] ||
                fail "$command requires $ACKNOWLEDGEMENT_FLAG"
            preflight_live_env_file "$env_file"
            ;;
        --cleanup)
            [[ -z "$env_file" && "$acknowledged" == false ]] ||
                fail "--cleanup does not accept live-run arguments"
            ;;
        *)
            fail "unknown command: $command"
            ;;
    esac

    resolve_worktree
    require_uat_target
    if [[ "$command" == "--cleanup" ]]; then
        docker image rm --force "$image_tag"
        return 0
    fi

    build_uat_image
    case "$command" in
        deterministic)
            run_deterministic
            ;;
        live)
            run_live "$env_file"
            ;;
        all)
            run_deterministic
            run_live "$env_file"
            ;;
    esac
}

main "$@"
