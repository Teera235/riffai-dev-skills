#!/usr/bin/env bash
# Create the agent's own VM: full-auto riffai-dev with only repos and the agent's identity on it.
# Dry run by default (prints the commands). Creating it costs money: the owner says yes, then APPLY=1.
#
#   PROJECT=my-dev-project SA=dev-agent@my-dev-project.iam.gserviceaccount.com ./vm/create_agent_vm.sh
#   APPLY=1 PROJECT=... SA=... ./vm/create_agent_vm.sh
#
# Defaults: e2-standard-4 (4 vCPU, 16 GB), 100 GB balanced disk, asia-southeast1-b, no inbound ports except
# IAP SSH, OS Login, Shielded VM. Runs around the clock (overnight agent loops); set STOP_AT to a UTC cron
# (e.g. STOP_AT="0 19 * * *" = 02:00 Bangkok) to stop it nightly instead.
set -euo pipefail
: "${PROJECT:?set PROJECT}" "${SA:?set SA (the agent service account)}"
NAME="${NAME:-dev-agent-1}"; ZONE="${ZONE:-asia-southeast1-b}"; REGION="${ZONE%-*}"
MACHINE="${MACHINE:-e2-standard-4}"; DISK_GB="${DISK_GB:-100}"; STOP_AT="${STOP_AT:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"

cmds=()
cmds+=("gcloud compute firewall-rules create ${NAME}-iap-ssh --project=$PROJECT --network=default --direction=INGRESS --action=ALLOW --rules=tcp:22 --source-ranges=35.235.240.0/20 --target-tags=$NAME")
if [ -n "$STOP_AT" ]; then
  cmds+=("gcloud compute resource-policies create instance-schedule ${NAME}-nightly-stop --project=$PROJECT --region=$REGION --vm-stop-schedule='$STOP_AT' --timezone=UTC")
fi
create="gcloud compute instances create $NAME --project=$PROJECT --zone=$ZONE --machine-type=$MACHINE \
--image-family=debian-12 --image-project=debian-cloud --boot-disk-size=${DISK_GB}GB --boot-disk-type=pd-balanced \
--service-account=$SA --scopes=cloud-platform --tags=$NAME --shielded-secure-boot --shielded-vtpm \
--metadata=enable-oslogin=TRUE --metadata-from-file=startup-script=$HERE/startup.sh --labels=purpose=dev-agent"
[ -n "$STOP_AT" ] && create="$create --resource-policies=${NAME}-nightly-stop"
cmds+=("$create")
cmds+=("gcloud compute ssh $NAME --project=$PROJECT --zone=$ZONE --tunnel-through-iap   # then: see vm/README.md")

for c in "${cmds[@]}"; do
  if [ "${APPLY:-0}" = "1" ]; then echo "+ $c"; eval "$c"; else echo "$c"; fi
done
[ "${APPLY:-0}" = "1" ] || echo "# dry run: nothing created. Re-run with APPLY=1 after the owner approves the cost."
