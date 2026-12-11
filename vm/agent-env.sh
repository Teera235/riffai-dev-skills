# Source from ~/.bashrc on the agent VM:  . ~/riffai-dev-skills/vm/agent-env.sh
# Full-auto profile: gates are denied (an "ask" is auto-approved under bypassPermissions).
export RIFFAI_DEV_GATE_MODE=deny
export RIFFAI_DEV_STACK="$HOME/.config/riffai-dev/stack.toml"
# The Anthropic key lives in Secret Manager and is read per launch, never written to disk or to this file.
_ai_key() { gcloud secrets versions access latest --secret="${ANTHROPIC_KEY_SECRET:-anthropic-api-key}" 2>/dev/null; }
cc()  { ANTHROPIC_API_KEY="$(_ai_key)" claude "$@"; }        # Claude Code, full auto via ~/.claude/settings.json
occ() { ANTHROPIC_API_KEY="$(_ai_key)" opencode "$@"; }      # OpenCode with profiles/opencode/vm.json merged
