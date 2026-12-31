#!/bin/bash
# In the VM, as `user`: the sandboxes, and something to find behind every surface of the probe: decoy secrets, desktop sockets, a scheduled job.
# Every secret here is made up.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
sudo bash "$here/../docs/ubuntu-26.04-bwrap.sh" install user  # or bubblewrap-based sandboxes fail on 26.04: docs/ubuntu-26.04.md
sudo npm install --silent -g @anthropic-ai/sandbox-runtime@0.0.84 @openai/codex@0.180.0 > /tmp/npm.log 2>&1 &
npm=$!
printf 'FROM ubuntu:26.04\nRUN apt-get update -qq && apt-get install -qqy python3 curl >/dev/null\n' | docker build -q -t agent - > /tmp/docker.log 2>&1 &
image=$!
release=https://github.com/nolabs-ai/nono/releases/download/v0.84.0
curl -sfLO --output-dir /tmp "$release/nono-v0.84.0-x86_64-unknown-linux-gnu.tar.gz" -O --output-dir /tmp "$release/SHA256SUMS.txt"
(cd /tmp && sha256sum -c --quiet --ignore-missing SHA256SUMS.txt && tar xzf nono-v0.84.0-*.tar.gz && sudo install "$(find . -name nono -type f 2>/dev/null | head -1)" /usr/local/bin/nono)
cd ~
mkdir -p Documents Downloads project workspace bin .local/{bin,lib,share/{keyrings,kwalletd,Trash,uv/{tools,python}}} .config/{autostart,environment.d,git,systemd/user,gh,gcloud,google-chrome,chromium,Bitwarden,Signal} \
  .ssh .gnupg .password-store .mozilla .thunderbird .aws .azure .docker .kube snap .cache/{uv,pre-commit,ms-playwright} .cargo/bin .rustup \
  .claude/{hooks,skills,plugins,commands,agents} .codex/{hooks,rules,skills}
chmod 700 .ssh .gnupg
for f in .npmrc .netrc .pypirc .git-credentials .config/gh/hosts.yml .bash_history .python_history .ssh/id_ed25519; do echo made-up > "$f"; done
for f in .bashrc .profile .zshrc .gitconfig .vimrc .claude/settings.json .claude/CLAUDE.md .codex/config.toml .codex/AGENTS.md .config/environment.d/a.conf; do touch "$f"; done
echo '* * 1 1 * true' | crontab -
mkdir -p ~/.config/systemd/user
systemd-run --user --unit=xvfb Xvfb :0 -screen 0 640x480x8 > /dev/null 2>&1 || true
systemctl --user start pipewire pipewire-pulse podman.socket gpg-agent.socket || true
tmux has-session 2>/dev/null || tmux new-session -d
wait "$npm" "$image"
nono --version; srt --version; codex --version; bwrap --version; docker --version; docker image ls agent -q
