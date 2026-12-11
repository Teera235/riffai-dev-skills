# Autonomy profiles: full auto on a VM, fewer prompts on the Mac

The more the agent can do without asking, the less there must be on the machine for it to damage. So the profile
follows the machine, not the mood.

| | VM profile (full auto) | Mac profile (fewer prompts) |
|---|---|---|
| Where | a VM of its own (`vm/create_agent_vm.sh`): repos, tools, the agent's own service account and GitLab token | the owner's laptop: Keychain, mail, personal files, client folders |
| Prompts | none (`bypassPermissions` / OpenCode `"*": "allow"`) | edits and safe commands allowed; the rest asks |
| Human gates | **denied** with a reason; the agent logs `STOP reason=gate` and reports, the owner says yes and runs or approves it | asked (prompt) |
| If it goes wrong | delete the VM, recreate it from the script | it happened on the laptop |

## Why gates are *denied* on the VM, not *asked*

Under `bypassPermissions`, a PreToolUse hook that answers `ask` is approved without a prompt (open Claude Code issue,
July 2026), while `deny` still blocks. A gate that silently passes is worse than no gate, so the VM profile sets
`RIFFAI_DEV_GATE_MODE=deny`: `gate_guard` then denies pushes to main, MR merges, prod deploys, terraform apply and
destructive SQL with a reason the agent can act on. The same commands are also in the profile's `permissions.deny`
list, a second fence that holds in every mode.

## Files

| Harness | VM | Mac |
|---|---|---|
| Claude Code | `profiles/claude-code/vm.settings.json` → `~/.claude/settings.json` on the VM | `profiles/claude-code/mac.settings.json` merged into `~/.claude/settings.json` |
| OpenCode | `profiles/opencode/vm.json` merged into `~/.config/opencode/opencode.json` | `profiles/opencode/mac.json` merged in the same way |

Both Mac profiles keep `ask` for: pushes, merges, deploys, IAM and billing changes, deleting files outside the repo,
reading `~/.ssh`, the Keychain (`security ...`) and `.env` files.

## What the agent still never does, on either machine

Prod deploys, pushes to main and merges without the owner's yes; creating or rotating credentials; paying or
changing billing; reading client data outside the project's allowed paths. These are rules in `riffai-dev` and
fences in the hook; the VM profile changes who is asked (nobody, so the action is refused and reported), not what is
allowed.
