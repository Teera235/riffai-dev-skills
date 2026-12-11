---
description: Record the owner's stack once per machine (GCP, GitLab, tools, agent identity, toolbox) and check it until clean
argument-hint: [vm | mac]
---

Use the `riffai-dev-env` skill to set up this machine. Machine type: $ARGUMENTS (empty means mac).

1. Read what is already here, without asking: `gcloud config list`, `gcloud auth list`, `gcloud projects list --limit 50`,
   `glab auth status`, `gh auth status`, `which` for the tools in `references/stack.example.toml`, and an existing
   `~/.config/riffai-dev/stack.toml` if there is one.
2. Draft `~/.config/riffai-dev/stack.toml` from `references/stack.example.toml` with every value you could read.
   Ask the owner for the rest in ONE message (dev and prod projects, GitLab group, Ops contact, budget default).
   No secrets in the file.
3. Run `scripts/env_check.py --fresh --strict`. For each problem, give the exact command and who runs it:
   - missing tool → the install command;
   - login missing → the owner runs `gcloud auth login`, `gcloud auth application-default login` or
     `glab auth login` in their own terminal (tokens never through chat);
   - agent identity (for a VM) → the service-account and role commands, dev projects only, for the owner to approve.
4. Repeat step 3 until it exits 0. Report the final `env_check.py` output and what the owner still has to do.
5. Remind the owner which profile goes with this machine (`references/autonomy.md`), and for a VM point to `vm/README.md`.
