# Agent VM: full-auto riffai-dev on a machine of its own

The VM holds repos, tools and the agent's own identity, nothing personal, so the agent can run without prompts.
Human gates (push to main, merges, prod deploys, IAM, billing) are **denied** there and come back to the owner as
`STOP reason=gate` lines. Why: `skills/riffai-dev-env/references/autonomy.md`.

## Once (owner, about 30 minutes)

1. **Agent identity** (`/rd-setup` prints these for your stack): a service account with roles on the dev projects
   only, and a GitLab account or project/group token with `api, read_repository, write_repository` and an expiry.
   No prod roles, no billing roles.
2. **Anthropic key into Secret Manager**, from your terminal, never through chat:
   `read -s KEY && printf %s "$KEY" | gcloud secrets create anthropic-api-key --data-file=- --project <dev project>; unset KEY`
   then grant the agent account `roles/secretmanager.secretAccessor` on that secret only.
3. **Create the VM** (dry run first, then `APPLY=1`):
   `PROJECT=<dev project> SA=<agent account> ./vm/create_agent_vm.sh`
   Size and price, asia-southeast1 on demand, about: e2-standard-2 (2 vCPU, 8 GB) USD 60/month,
   e2-standard-4 (4 vCPU, 16 GB) USD 120/month, running 24/7, plus about USD 10 for 100 GB disk. Check the
   current price in the console before applying. Check the project's `default` network has no rule opening port 22
   to 0.0.0.0/0 (`default-allow-ssh`); the script only opens SSH to Google's IAP range.
4. **On the VM** (`gcloud compute ssh <name> --tunnel-through-iap`), after `/var/log/agent-setup.log` ends:
   ```bash
   git clone <your riffai-dev-skills remote> ~/riffai-dev-skills
   echo '. ~/riffai-dev-skills/vm/agent-env.sh' >> ~/.bashrc && . ~/.bashrc
   mkdir -p ~/.claude && cp ~/riffai-dev-skills/profiles/claude-code/vm.settings.json ~/.claude/settings.json
   glab auth login --hostname <gitlab host>        # paste the agent token here, in the VM terminal
   mkdir -p ~/.config/riffai-dev && cp <your stack.toml> ~/.config/riffai-dev/stack.toml   # set runs_on = "vm"
   python3 ~/riffai-dev-skills/skills/riffai-dev-env/scripts/env_check.py --fresh --strict
   ```
   Install the plugin in Claude Code (`/plugin marketplace add`, as in the main README) or run
   `opencode/install.sh` and merge `profiles/opencode/vm.json` for OpenCode.

## Every day

`tmux new -s work`, then `cc` (Claude Code) or `occ` (OpenCode) in the project folder. Detach with `Ctrl-b d`;
the work keeps going when you close the laptop. Read `STOP reason=gate` lines in the progress file and approve
from the Mac.

## Turning it off

`gcloud compute instances stop <name>` stops compute charges (the disk still costs about USD 10/month).
Deleting the VM and recreating it from the script loses nothing that is pushed.
