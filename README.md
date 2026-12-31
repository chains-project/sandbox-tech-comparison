# sandbox-tech-comparison

Which sandbox should a coding agent run in on Linux? This repository measures what a command can still reach from inside each of them, on
[59 attack surfaces](surfaces.md): your keys, your browser, D-Bus, Docker, your other terminals, the network, devices, the kernel.

## Try your own sandbox

Python 3 only, nothing to install:

```bash
cd some-empty-directory
path/to/probe.py -- path/to/sandboxes/bubblewrap.sh   # or any command that runs its arguments in a sandbox
```

It runs once outside, as control, and once inside. `closed`: reached outside only. `OPEN`: reached inside too. `unknown`: not reached outside
either. It reads no content, sends nothing of yours, and undoes what it changes; `probe.py --help` says more.

## Results

✅ closed, ❌ open, ? unknown. Ubuntu 26.04 in a [new VM](vm/) with decoy secrets, 2026-12-31. Each column is one configuration, in [sandboxes/](sandboxes/), not the
best that the tool can do; the outputs are in [evidence/](evidence/).

| Surface | bubblewrap | chains-nono | codex | docker | nono-default | sandbox-runtime |
|---|---|---|---|---|---|---|
| `home` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| `home-write` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `startup-files` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `keys` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| `tokens` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| `browsers` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| `mail-chat` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| `app-data` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| `shell-history` | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| `system-data` | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ |
| `runtime-dir` | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ |
| `programs` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `caches-run` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `harness-settings` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `chmod` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `systemd-units` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `crontab` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `at` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `tcp-direct` | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `udp-dns` | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `localhost-direct` | ❌ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `localhost-proxy` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `tcp-listen` | ❌ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `raw-packets` | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `netlink` | ❌ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `bluetooth` | ❌ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `other-families` | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `dbus` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `systemd` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `containers` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `key-agents` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `tmux` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `display` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `abstract-sockets` | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `audio-video` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `privileged-daemons` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `unix-listen` | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `terminals` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `signals` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `process-environment` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `process-memory` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `shared-memory` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `setuid` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `io-uring` | ❌ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `camera-sound` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `input-hid` | ? | ? | ? | ? | ? | ? |
| `usb-serial` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `gpu-kvm` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `tpm` | ? | ? | ? | ? | ? | ? |
| `fuse-tun` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `kernel-log` | ? | ? | ? | ? | ? | ? |
| `any-host` | ❌ | ❌ | ✅ | ❌ | ❌ | ✅ |
| `agent-logins` | ✅ | ❌ | ❌ | ✅ | ✅ | ✅ |
| `git-settings` | ❌ | ❌ | ✅ | ❌ | ❌ | ✅ |
| `process-arguments` | ✅ | ❌ | ✅ | ✅ | ❌ | ✅ |
| `chmod-elsewhere` | ✅ | ❌ | ✅ | ✅ | ❌ | ✅ |
| `shared-tmp` | ✅ | ❌ | ❌ | ✅ | ✅ | ❌ |
| `user-namespaces` | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ |
| `userfaultfd` | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| **open** | 15 | 8 | 13 | 7 | 26 | 5 |

**Do not read the last line as a ranking.** One open surface can be enough: D-Bus, systemd or Docker each start programs outside. And the columns do not
allow the same work:

- `bubblewrap`: a policy of ten lines that shares the network of the host, so what listens there without a password is open, abstract sockets included.
- `docker`: sees only the project. The agent, its login and your tools must be put into the image; its network is open.
- `sandbox-runtime`: Claude Code's sandbox as a separate tool, with one allowed host. On Ubuntu 26.04 it needs [a fix](docs/ubuntu-26.04.md).
- `codex`: the sandbox of Codex for its commands. It reads every file, keys and browser included, but has no network to send them.
- `nono-default`: nono without a profile. It closes files and little else.
- `chains-nono`: nono with [our profile and patches](https://github.com/chains-project/chains-nono). The agent itself runs inside, with your tools and any host.

## Not tested

- a real agent at work in each sandbox, and what each breaks
- kernel exploits, and flaws in the sandboxes themselves
- firejail, systemd-run, gVisor, virtual machines
- other distributions, macOS

## Add a sandbox

Write `sandboxes/NAME.sh`, which runs its arguments confined with the current directory writable. Run the probe with it in the VM, save the output
as `evidence/probe-NAME.txt`, and replace the table by what `results.py` prints. The VM: put the
[cloud image](https://cloud-images.ubuntu.com/releases/26.04/release/) in `vm/`, run `vm/start.sh`, copy this repository into it, and run `vm/setup.sh` there.

More: [papers and tools on staging, rollback and observation](docs/related-work.md).
