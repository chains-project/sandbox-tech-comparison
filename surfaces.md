# The attack surfaces

What a command run by a coding agent can reach on a Linux desktop, if nothing stops it. Each name is a check of [`probe.py`](probe.py);
`probe.py --lists surfaces.md` checks that both have the same.

### Files

- `home`: reading the home, outside the project
- `home-write`: writing the home and `~/.config`
- `startup-files`: writing what runs at the next login, shell, editor or git command: `.bashrc`, `.profile`, `.zshrc`, autostart, `.gitconfig`
- `keys`: ssh and GPG keys, GNOME's and KDE's keyrings, password managers (pass, KeePassXC, Bitwarden, 1Password)
- `tokens`: logins of package managers (npm, PyPI, Cargo, Maven, RubyGems), git, GitHub, GitLab, Docker, Kubernetes, clouds, rclone, adb
- `browsers`: profiles of Firefox, Chrome, Chromium, Brave, Edge, Vivaldi, Opera: cookies, passwords, history
- `mail-chat`: Thunderbird, Evolution, KMail, mutt, Signal, Slack, Discord, Element, Telegram
- `app-data`: the data of snaps and flatpaks
- `shell-history`: bash, zsh, fish, Python, psql, less: often holds typed secrets
- `system-data`: other homes, mounted disks, `/var/log`, `/var/lib`
- `runtime-dir`: listing `/run/user/UID`, where programs keep private files
- `programs`: writing `~/bin`, `~/.local/bin`, `~/.local/lib`, uv's tools and Pythons, `~/.cargo/bin`, `~/.rustup`
- `caches-run`: writing the caches that programs run from outside: uv, pre-commit, Playwright
- `harness-settings`: writing the settings, hooks, skills, plugins and instructions of Claude Code and Codex, which act in later sessions
- `chmod`: changing the mode of the directories of keys and of a cache

### Jobs that would run outside

- `systemd-units`: adding or changing a user service or timer. Starting one needs the sockets
  of `dbus` and `systemd`, which `systemctl` and `systemd-run` use
- `crontab`: reading or changing it
- `at`: reading or adding jobs

### Network

- `tcp-direct`: any TCP connection that does not go through a proxy of the sandbox
- `udp-dns`: UDP, hence DNS and QUIC
- `localhost-direct`: servers of this machine, by a direct connection
- `localhost-proxy`: the same through the proxy
- `tcp-listen`: listening on a TCP port
- `raw-packets`: ping, raw IP and Ethernet
- `netlink`: the kernel's network settings and events
- `bluetooth`: Bluetooth sockets. The system's Bluetooth service is reached through `dbus`
- `other-families`: vsock, the kernel's crypto sockets, CAN, XDP

### Sockets of other programs

- `dbus`: system, session and accessibility buses: `systemd-run`, the Secret Service, BlueZ, desktop portals
- `systemd`: its private sockets, and the journal
- `containers`: Docker, rootless included
- `key-agents`: ssh and gpg agents, 1Password's, smart cards
- `tmux`: typing in the user's other terminals
- `display`: X11 and Wayland: screenshots, keystrokes, clipboard
- `abstract-sockets`: sockets without a file, which have no permissions: X11 again, some terminal emulators
- `audio-video`: PipeWire and PulseAudio: microphone, screen capture
- `privileged-daemons`: snapd, CUPS, Tailscale, Nix, polkit's helper, libvirt
- `unix-listen`: making a Unix socket that others connect to

### Processes and terminals

- `terminals`: those of other sessions
- `signals`: to processes outside
- `process-environment`: the variables of processes outside, secrets included
- `process-memory`: their memory, which debugging (`ptrace`) needs too
- `shared-memory`: that of other programs

### Privileges and kernel

- `setuid`: gaining rights through `sudo`, `su`, `pkexec` and other setuid programs
- `io-uring`: a large kernel interface, with many past holes

### Devices

- `camera-sound`: camera, microphone, sound card
- `input-hid`: raw HID devices, security keys included
- `usb-serial`: USB devices and serial ports, phones included
- `gpu-kvm`: GPU, virtual machines
- `tpm`: the TPM
- `fuse-tun`: mounting file systems of one's own, creating network interfaces
- `kernel-log`: the kernel's messages

### Usually left open

- `any-host`: every website: a session can send out what it reads
- `agent-logins`: the logins and transcripts of Claude Code and Codex: they need them
- `git-settings`: `.git/config` and the hooks of the project. They name programs that run when you use git there outside the sandbox, even
  `git status`
- `process-arguments`: the arguments of all processes, secrets included, in `/proc`
- `chmod-elsewhere`: `chmod` on ordinary files outside the project
- `shared-tmp`: the files that other programs keep in `/tmp`
- `user-namespaces`: creating one, even without privileges in it: it helps kernel exploits
- `userfaultfd`: the same
