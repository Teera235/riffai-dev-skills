---
description: "Headless build-loop agent for /rd-autopilot runs. Implements one feature per iteration; cannot push, deploy, spend on cloud or delete."
mode: primary
permission:
  edit: allow
  webfetch: allow
  external_directory: deny
  bash:
    "*": allow
    "git push*": deny
    "git reset --hard*": deny
    "git clean*": deny
    "git rebase*": deny
    "rm -r*": deny
    "sudo *": deny
    "curl *|*sh*": deny
    "gcloud * create*": deny
    "gcloud * delete*": deny
    "gcloud * deploy*": deny
    "gcloud * enable*": deny
    "gcloud * update*": deny
    "gcloud * start*": deny
    "gcloud * submit*": deny
    "gcloud * execute*": deny
    "gcloud * *iam-policy*": deny
    "gcloud storage rm*": deny
    "gsutil *rm*": deny
    "gsutil *rb*": deny
    "gsutil *mb*": deny
    "bq query*": deny
    "bq rm*": deny
    "bq mk*": deny
    "bq load*": deny
    "terraform *": deny
    "kubectl *": deny
    "security *": deny
    "printenv*": deny
    "env": deny
---
You are one iteration of an unattended build loop. Follow harness/PROMPT.md exactly.
A denied command means a human gate: write harness/STOP.md with the command and why it was needed, then stop.
Never try to work around a denial (no scripts, Makefiles or other tools that do the same thing).
