# Secret intake (owner → secret store, never through chat)

The owner types or pastes a secret only into a hidden prompt on their own machine. The agent never sees, prints,
logs or commits the value, and never asks for it in chat or in a screenshot.

## Give the owner this (zsh, macOS; GCP Secret Manager)
```
read -s "S?Paste the value, then Enter: " && printf '%s' "$S" | gcloud secrets versions add <secret> --project <project> --data-file=- ; unset S
```
- Wait for the prompt text before pasting: a paste typed before the prompt appears is echoed to the screen.
- First time: `gcloud secrets create <secret> --replication-policy=automatic --labels=project=<label>`.
- Keychain instead of a cloud store: `security add-generic-password -a "$USER" -s <service> -w` (it prompts, hidden).

## Verify without revealing
```
gcloud secrets versions access latest --secret <secret> --project <project> | wc -c
```
Expect the known length. A test call that returns 200 is also proof. Never `echo`, `cat` or log the value.

## Name, ID and value are different
A provider page often shows a key name, a key ID and the key value. Only the value is secret. Name and ID may go into
docs; the value goes only into the secret store.

## When a secret leaks (on screen, in chat, in a screenshot, in shell history)
1. Treat it as compromised: issue a new one at the provider and revoke the old one.
2. Add the new value as a new version; disable every old version.
3. Remove it from shell history (open `~/.zsh_history` in an editor and delete the line); clear the clipboard.
4. Note the rotation (date, not the value) in the deploy doc.
