#!/usr/bin/env bash
# First-boot install for the agent VM (Debian 12). Re-runs are safe. Log: /var/log/agent-setup.log
exec >>/var/log/agent-setup.log 2>&1
set -x
[ -f /opt/agent-setup.done ] && exit 0
apt-get update
apt-get install -y git curl jq ripgrep tmux python3 python3-venv python3-pip gdal-bin docker.io unzip ca-certificates gnupg
# Node 22 (Claude Code, Playwright MCP)
curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && apt-get install -y nodejs
npm install -g @anthropic-ai/claude-code opencode-ai @playwright/mcp
npx -y playwright install-deps chromium || true
# gh and glab
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg -o /usr/share/keyrings/githubcli-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" > /etc/apt/sources.list.d/github-cli.list
apt-get update && apt-get install -y gh
GLAB_URL=$(curl -fsSL https://gitlab.com/api/v4/projects/gitlab-org%2Fcli/releases | jq -r '.[0].assets.links[] | select(.name|test("linux_amd64.deb$")) | .url' | head -1)
[ -n "$GLAB_URL" ] && curl -fsSL "$GLAB_URL" -o /tmp/glab.deb && apt-get install -y /tmp/glab.deb
# uv and duckdb (for every user)
curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh
pip3 install --break-system-packages duckdb
touch /opt/agent-setup.done
