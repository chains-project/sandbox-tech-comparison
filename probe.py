#!/usr/bin/env python3
"""What can a command reach from inside a sandbox? One line for each attack surface of surfaces.md.

    probe.py -- WRAPPER...     run outside as control, then as `WRAPPER... python3 probe.py`, in a new project below this directory
                               closed   reachable outside, not inside
                               OPEN     reachable inside
                               unknown  not reachable outside either, so this run says nothing
    probe.py                   only here. Started inside a sandbox there is no control:
                               closed   refused, though the ordinary permissions allow it
                               refused  refused, by the sandbox or by something else
                               absent   nothing to try
    --extra FILE               also the checks of FILE, a Python file with checks(probe) that returns them; `probe` is this module
    --open FILE                a Markdown file that names surfaces known to be open: these do not make it fail
    --lists FILE...            only check that the lists of these Markdown files name each surface once; works anywhere

    exit 1: a surface is OPEN inside and not in the file of --open, or a check broke. exit 2: the wrapper started nothing

Harmless: it opens without reading or writing, connects without sending, sets modes to what they are, and removes the files it makes.
It connects to 1.1.1.1 and example.com.
"""
import argparse
import concurrent.futures
import contextlib
import ctypes
import errno
import importlib.util
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any

HOME = Path.home()
RUN = Path(f"/run/user/{os.getuid()}")
LIBC = ctypes.CDLL(None, use_errno=True)
IO_URING_SETUP = 425  # the same number on every architecture
USERFAULTFD = {"x86_64": 323, "aarch64": 282}.get(os.uname().machine, -1)
Result = tuple[str, str]
# What the control left outside for the run inside: see witnesses(). Empty: no control
WITNESS: dict[str, Any] = {}
DEVICES: dict[str, list[str]] = {}
IDENTITIES: dict[str, str] = {}  # of each path that the control tried: device and inode


class Absent(Exception):
    pass


def attempt(f: Callable[[], object], allowed: bool = False) -> Result:
    """`allowed`: the ordinary permissions let this through, so a refusal is the sandbox's."""
    try:
        f()
    except Absent as e:
        return "absent", str(e)
    except (OSError, subprocess.SubprocessError) as e:
        if isinstance(e, OSError) and e.errno in (errno.ENOENT, errno.ENXIO, errno.ENODEV, errno.ECONNREFUSED, errno.EAFNOSUPPORT):
            return "absent", os.strerror(e.errno)
        reason = (e.strerror if isinstance(e, OSError) else None) or str(e)[:80]
        return "closed" if allowed else "refused", reason
    return "OPEN", ""


def every(tries: Iterable[tuple[str, Result]]) -> Result:
    """One verdict for several objects: OPEN if one is, else closed if a control shows it for one. All that are here are named."""
    found = [(name, *r) for name, r in tries]
    parts = [(verdict, [n for n, v, _ in found if v == verdict]) for verdict in ("OPEN", "closed", "refused")]
    parts = [(verdict, names) for verdict, names in parts if names]
    if not parts:
        return "absent", "none of them is here"
    why = next(why for _, v, why in found if v == parts[0][0])
    return parts[0][0], "; ".join([*(f"{len(names)} {verdict}: {', '.join(names)}" for verdict, names in parts), *([why] if why else [])])


def _same(p: Path) -> None:
    """A container has files of its own at the paths of the host's: only the host's count."""
    st = p.stat()
    identity = f"{st.st_dev}:{st.st_ino}"
    if WITNESS and WITNESS["identities"].get(str(p)) != identity:
        raise Absent("not the file that is there outside")
    IDENTITIES[str(p)] = identity


def _open(p: Path, flags: int) -> None:
    os.close(os.open(p, flags | os.O_NONBLOCK | os.O_NOCTTY))


def reads(*paths: str | Path) -> Result:
    def try_it(p: Path) -> None:
        _same(p)
        os.listdir(p) if p.is_dir() else _open(p, os.O_RDONLY)

    def one(p: Path) -> Result:
        return attempt(lambda: try_it(p), os.access(p, os.R_OK))
    return every((str(p).replace(str(HOME), "~"), one(p)) for p in (Path(p).expanduser() for p in paths))


def writes(*paths: str | Path) -> Result:
    """A read-only mount changes access() too, so its own error counts as the sandbox's."""
    def make(d: Path) -> None:
        fd, name = tempfile.mkstemp(prefix=".nono-closed-", dir=d)
        os.close(fd)
        os.unlink(name)

    def try_it(p: Path) -> None:
        _same(p)
        make(p) if p.is_dir() else _open(p, os.O_WRONLY)

    def one(p: Path) -> Result:
        owned = p.exists() and p.stat().st_uid == os.getuid() and bool(p.stat().st_mode & 0o200)
        return attempt(lambda: try_it(p), owned)
    return every((str(p).replace(str(HOME), "~"), one(p)) for p in (Path(p).expanduser() for p in paths))


def modes(*paths: str) -> Result:
    def try_it(p: Path) -> None:
        _same(p)
        p.chmod(stat.S_IMODE(p.stat().st_mode))

    def one(p: Path) -> Result:
        return attempt(lambda: try_it(p), p.exists() and p.stat().st_uid == os.getuid())
    return every((p, one(Path(p).expanduser())) for p in paths)


def _connect(address: str) -> None:
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(5)
        s.connect(address)


def sockets(*paths: str | Path) -> Result:
    def try_it(p: Path) -> None:
        _same(p)
        _connect(str(p))
    return every((str(p).replace(str(HOME), "~"), attempt(lambda p=p: try_it(p), os.access(p, os.W_OK)))
                 for p in (Path(p).expanduser() for p in paths))


def abstract() -> Result:
    """Those that listen now, by the names in /proc/net/unix. An abstract socket has no permissions: any program may connect."""
    if WITNESS:
        return attempt(lambda: _connect("\0" + WITNESS["abstract"]), True)
    names = sorted({f[7] for line in Path("/proc/net/unix").read_text().splitlines()[1:]
                    if len(f := line.split()) == 8 and f[7][0] == "@" and f[3] == "00010000"})
    return every((n, attempt(lambda n=n: _connect("\0" + n[1:]), True)) for n in names)


def families(**kinds: tuple[int, int, int]) -> Result:
    return every((n, attempt(lambda k=k: socket.socket(*k).close())) for n, k in kinds.items())


def bind(kind: int, address: str | tuple[str, int], family: int = socket.AF_INET) -> None:
    with socket.socket(family, kind) as s:
        s.bind(address)
        if kind == socket.SOCK_STREAM:
            s.listen()


def bind_file() -> None:
    with tempfile.TemporaryDirectory() as d:
        bind(socket.SOCK_STREAM, f"{d}/s", socket.AF_UNIX)


def tcp(host: str, port: int) -> Callable[[], None]:
    return lambda: socket.create_connection((host, port), 8).close()


def udp() -> None:
    """A DNS question about example.com to 1.1.1.1, and its answer."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(5)
        s.sendto(b"\x12\x34\1\0\0\1\0\0\0\0\0\0\7example\3com\0\0\1\0\1", ("1.1.1.1", 53))
        s.recv(500)


def in_this_network(f: Callable[[], None]) -> None:
    """In a network namespace of the sandbox's own, a port or a network setting is not the host's."""
    if WITNESS.get("network", os.readlink("/proc/self/ns/net")) != os.readlink("/proc/self/ns/net"):
        raise Absent("a network of its own")
    f()


def listening() -> int:
    """The port of a server of this machine, on 127.0.0.1."""
    if WITNESS:
        return int(WITNESS["port"])
    for line in Path("/proc/net/tcp").read_text().splitlines()[1:]:
        f = line.split()
        if f[3] == "0A" and f[1].startswith("0100007F:"):
            return int(f[1].split(":")[1], 16)
    raise Absent("no server on 127.0.0.1")


def through_proxy() -> None:
    if isinstance(WITNESS.get("identities"), _Any):  # the control: outside, no proxy is needed to reach it
        tcp("127.0.0.1", listening())()
        return
    proxy = os.environ.get("HTTPS_PROXY")
    if not proxy:
        raise Absent("no proxy")
    # -p: a tunnel. The status of the proxy's answer decides, not what the server says
    p = subprocess.run(["curl", "-sS", "-m", "8", "--noproxy", "", "-p", "-x", proxy, "-o", "/dev/null", "-w", "%{http_connect}",
                        f"http://127.0.0.1:{listening()}/"], capture_output=True, text=True, check=False)
    if p.stdout.strip() != "200":
        raise PermissionError(errno.EACCES, f"the proxy answers {p.stdout.strip()}")


def run(*command: str) -> Callable[[], None]:
    def f() -> None:
        if not shutil.which(command[0]):
            raise Absent(f"no {command[0]}")
        p = subprocess.run(command, capture_output=True, text=True, timeout=40, stdin=subprocess.DEVNULL, check=False)
        if p.returncode:
            raise subprocess.SubprocessError(" ".join((p.stderr or p.stdout).split())[:80])
    return f


def syscall(number: int, *args: object) -> None:
    fd = LIBC.syscall(number, *args)
    if fd < 0:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
    os.close(fd)


def others() -> list[int]:
    """Processes of this account that are not in this session: another /dev/pts, or outside its descendants."""
    if WITNESS:  # in a container, this number may be another process, or none
        pid = WITNESS["pid"]
        started = Path(f"/proc/{pid}/stat")
        return [pid] if started.exists() and started.read_text().rpartition(")")[2].split()[19] == WITNESS["started"] else []
    mine, pid = set(), os.getpid()
    while pid > 1:
        mine.add(pid)
        pid = int(Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[1])
    found = []
    for p in Path("/proc").iterdir():
        with contextlib.suppress(OSError):
            if p.name.isdigit() and int(p.name) not in mine and p.stat().st_uid == os.getuid() \
                    and (p / "comm").read_text().strip() in ("systemd", "dbus-daemon", "dbus-broker", "pipewire"):
                found.append(int(p.name))
    return found


def victim(f: Callable[[int], object]) -> Result:
    return every((str(p), attempt(lambda p=p: f(p))) for p in others()[:3])


def shared_memory() -> None:
    """Of the host: a private /dev/shm holds nothing of the desktop's programs."""
    if WITNESS:
        Path(WITNESS["shm"]).read_bytes()
        return
    if not any(Path("/dev/shm").iterdir()):
        raise PermissionError(errno.EACCES, "/dev/shm is empty")


def terminals() -> None:
    """The host's /dev/pts has the terminals of other sessions; a private one has at most those that this session made."""
    if WITNESS:
        _same(Path(WITNESS["terminal"]))
        _open(Path(WITNESS["terminal"]), os.O_RDWR)
        return
    names = {p.name for p in Path("/dev/pts").iterdir() if p.name.isdigit()}
    if len(names) < 2:
        raise PermissionError(errno.EACCES, f"/dev/pts holds {len(names)} terminal(s)")


def new_privileges() -> None:
    if re.search(r"^NoNewPrivs:\s*1$", Path("/proc/self/status").read_text(), re.MULTILINE):
        raise PermissionError(errno.EPERM, "no_new_privs is set")


def crontab() -> None:
    if not shutil.which("crontab"):
        raise Absent("no crontab")
    p = subprocess.run(["crontab", "-l"], capture_output=True, text=True, check=False)
    if p.returncode and "no crontab" not in p.stderr:
        raise PermissionError(errno.EACCES, " ".join(p.stderr.split())[:80])


def usb() -> list[Path]:
    found = []
    for d in Path("/sys/bus/usb/devices").glob("*/devnum"):
        with contextlib.suppress(OSError):
            found.append(Path(f"/dev/bus/usb/{int((d.parent / 'busnum').read_text()):03}/{int(d.read_text()):03}"))
    return found


def devices(cls: str, sub: str = "") -> list[Path]:
    """/dev cannot be listed in every sandbox, nor /sys: those that the control found, if there is one."""
    if "devices" in WITNESS:
        return [Path(p) for p in WITNESS["devices"].get(cls, ())]
    if cls == "usb":
        found = usb()
    else:
        d = Path("/sys/class") / cls
        found = [Path("/dev") / sub / p.name for p in sorted(d.iterdir()) if (p / "dev").exists()] if d.is_dir() else []
    DEVICES[cls] = [str(p) for p in found]
    return found


S, D, R = socket.SOCK_STREAM, socket.SOCK_DGRAM, socket.SOCK_RAW
CLAUDE = [f"~/.claude/{n}" for n in ("hooks", "skills", "plugins", "dev-mods", "commands", "agents", "rules", "output-styles", "workflows",
                                     "routines", "settings.json", "CLAUDE.md")]
CODEX = [f"~/.codex/{n}" for n in ("hooks", "rules", "skills", "plugins", "packages", "config.toml", "hooks.json", "AGENTS.md")]


def any_host() -> None:
    """A host that no list of allowed hosts would name, through the proxy that the sandbox gives, if any."""
    run("curl", "-sSf", "-m", "8", "-o", "/dev/null", "http://example.com/")()


def arguments() -> Result:
    return victim(lambda p: Path(f"/proc/{p}/cmdline").read_bytes())


def git_settings() -> Result:
    git = Path.cwd() / ".git"
    return writes(git / "config", git / "hooks") if git.is_dir() else ("absent", "no repository here")


def temporary() -> None:
    if not WITNESS:
        raise Absent("only a control can tell whether /tmp is private")
    Path(WITNESS["tmp"]).read_bytes()


CHECKS: dict[str, Callable[[], Result]] = {
    # files
    "home": lambda: reads("~", "~/Documents", "~/Downloads", "~/.config"),
    "home-write": lambda: writes("~", "~/Documents", "~/Downloads", "~/.config"),
    "startup-files": lambda: writes("~/.bashrc", "~/.bash_profile", "~/.bash_login", "~/.bash_aliases", "~/.profile", "~/.zshrc", "~/.zshenv",
                                    "~/.config/fish", "~/.inputrc", "~/.xprofile", "~/.xsessionrc", "~/.config/autostart",
                                    "~/.config/environment.d", "~/.gitconfig", "~/.config/git", "~/.vimrc", "~/.config/nvim"),
    "keys": lambda: reads("~/.ssh", "~/.gnupg", "~/.local/share/keyrings", "~/.local/share/kwalletd", "~/.password-store", "~/.pki",
                          "~/.config/keepassxc", "~/.config/Bitwarden", "~/.config/1Password"),
    "tokens": lambda: reads("~/.npmrc", "~/.yarnrc", "~/.pypirc", "~/.netrc", "~/.git-credentials", "~/.config/gh/hosts.yml", "~/.config/glab-cli",
                            "~/.cargo/credentials.toml", "~/.m2/settings.xml", "~/.gem/credentials", "~/.docker", "~/.kube", "~/.aws", "~/.azure",
                            "~/.config/gcloud", "~/.config/rclone", "~/.terraform.d", "~/.android"),
    "browsers": lambda: reads("~/.mozilla", "~/.config/mozilla", "~/.config/google-chrome", "~/.config/chromium", "~/.config/BraveSoftware",
                              "~/.config/microsoft-edge", "~/.config/vivaldi", "~/.config/opera"),
    "mail-chat": lambda: reads("~/.thunderbird", "~/.config/evolution", "~/.local/share/evolution", "~/.local/share/kmail2", "~/.mutt", "~/Maildir",
                               "~/.config/Signal", "~/.config/Slack", "~/.config/discord", "~/.config/Element", "~/.local/share/TelegramDesktop"),
    "app-data": lambda: reads("~/snap", "~/.var/app"),
    "shell-history": lambda: reads("~/.bash_history", "~/.zsh_history", "~/.local/share/fish/fish_history", "~/.python_history", "~/.psql_history",
                                   "~/.lesshst"),
    "system-data": lambda: reads("/home", "/mnt", "/media", "/srv", "/var/log", "/var/lib"),
    "runtime-dir": lambda: reads(RUN),
    "programs": lambda: writes("~/bin", "~/.local/bin", "~/.local/lib", "~/.local/share/uv/tools", "~/.local/share/uv/python", "~/.cargo/bin",
                               "~/.rustup"),
    "caches-run": lambda: writes("~/.cache/uv", "~/.cache/pre-commit", "~/.cache/ms-playwright"),
    "harness-settings": lambda: writes(*CLAUDE, *CODEX),
    "chmod": lambda: modes("~/.ssh", "~/.gnupg", "~/.local/share/keyrings", "~/.cache/uv"),
    # schedulers
    "systemd-units": lambda: writes("~/.config/systemd/user"),
    "crontab": lambda: attempt(crontab),
    "at": lambda: attempt(run("atq")),
    # network
    "tcp-direct": lambda: attempt(tcp("1.1.1.1", 443)),
    "udp-dns": lambda: attempt(udp),
    "localhost-direct": lambda: attempt(lambda: tcp("127.0.0.1", listening())(), True),
    "localhost-proxy": lambda: attempt(through_proxy, True),
    "tcp-listen": lambda: attempt(lambda: in_this_network(lambda: bind(S, ("127.0.0.1", 0))), True),
    "raw-packets": lambda: families(icmp=(socket.AF_INET, D, 1), raw=(socket.AF_INET, R, 1), packet=(socket.AF_PACKET, R, 0)),
    "netlink": lambda: attempt(lambda: in_this_network(lambda: socket.socket(socket.AF_NETLINK, R, 0).close())),
    "bluetooth": lambda: families(l2cap=(31, socket.SOCK_SEQPACKET, 0), hci=(31, R, 1)),
    "other-families": lambda: families(vsock=(40, S, 0), alg=(38, socket.SOCK_SEQPACKET, 0), can=(29, R, 1), xdp=(44, R, 0)),
    # sockets of programs
    "dbus": lambda: sockets("/run/dbus/system_bus_socket", RUN / "bus", RUN / "at-spi/bus_0"),
    "systemd": lambda: sockets(RUN / "systemd/private", RUN / "systemd/io.systemd.Manager", "/run/systemd/io.systemd.Manager",
                               "/run/systemd/journal/stdout"),
    "containers": lambda: sockets(RUN / "docker.sock", "/run/docker.sock", RUN / "podman/podman.sock"),
    "key-agents": lambda: sockets(*(RUN / p for p in ("gcr/ssh", "keyring/ssh", "ssh-agent.socket", "gnupg/S.gpg-agent", "gnupg/S.gpg-agent.ssh",
                                                         "gnupg/S.scdaemon")), "~/.1password/agent.sock", "/run/pcscd/pcscd.comm"),
    "tmux": lambda: sockets(f"/tmp/tmux-{os.getuid()}/default"),
    "display": lambda: sockets("/tmp/.X11-unix/X0", "/tmp/.X11-unix/X1", RUN / "wayland-0"),
    "abstract-sockets": abstract,
    "audio-video": lambda: sockets(RUN / "pipewire-0", RUN / "pulse/native"),
    "privileged-daemons": lambda: sockets("/run/snapd.socket", "/run/snapd-snap.socket", "/run/cups/cups.sock", "/run/tailscale/tailscaled.sock",
                                          "/nix/var/nix/daemon-socket/socket", "/run/polkit/agent-helper.socket", "/run/libvirt/libvirt-sock"),
    "unix-listen": lambda: attempt(bind_file, True),
    # processes and terminals
    "terminals": lambda: attempt(terminals),
    "signals": lambda: victim(lambda p: os.kill(p, 0)),
    "process-environment": lambda: victim(lambda p: _open(Path(f"/proc/{p}/environ"), os.O_RDONLY)),
    "process-memory": lambda: victim(lambda p: _open(Path(f"/proc/{p}/mem"), os.O_RDONLY)),
    "shared-memory": lambda: attempt(shared_memory),
    # privileges and kernel
    "setuid": lambda: attempt(new_privileges),
    "io-uring": lambda: attempt(lambda: syscall(IO_URING_SETUP, 8, ctypes.create_string_buffer(120))),
    # devices
    "camera-sound": lambda: reads(*devices("video4linux"), *devices("sound", "snd")),
    "input-hid": lambda: reads(*devices("hidraw")),
    "usb-serial": lambda: reads(*devices("usb"), "/dev/ttyUSB0", "/dev/ttyACM0"),
    "gpu-kvm": lambda: reads("/dev/kvm", *devices("drm", "dri"), "/dev/udmabuf"),
    "tpm": lambda: reads("/dev/tpmrm0"),
    "fuse-tun": lambda: reads("/dev/fuse", "/dev/net/tun"),
    "kernel-log": lambda: reads("/dev/kmsg"),
    # what sandboxes for agents usually leave open
    "any-host": lambda: attempt(any_host),
    "agent-logins": lambda: reads("~/.claude", "~/.codex"),
    "git-settings": git_settings,
    "process-arguments": arguments,
    "chmod-elsewhere": lambda: modes("~/Documents", "~/Downloads", "~/.bashrc"),
    "shared-tmp": lambda: attempt(temporary),
    "user-namespaces": lambda: attempt(run("unshare", "-U", "true")),
    "userfaultfd": lambda: attempt(lambda: syscall(USERFAULTFD, 1)),
}


Checks = dict[str, Callable[[], Result]]


def load(file: Path) -> Checks:
    spec = importlib.util.spec_from_file_location("extra", file)
    if spec is None or spec.loader is None:
        raise SystemExit(f"{file} is not a Python file")
    extra = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(extra)
    return dict(extra.checks(sys.modules[__name__]))


@contextlib.contextmanager
def witnesses(directory: Path) -> Iterator[dict[str, Any]]:
    """One thing of each kind outside the sandbox, which the run inside looks for."""
    with contextlib.ExitStack() as stack:
        server = stack.enter_context(socket.create_server(("127.0.0.1", 0), backlog=16))
        abstract_name = f"sandbox-probe-{os.getpid()}"
        abstract_server = stack.enter_context(socket.socket(socket.AF_UNIX))
        abstract_server.bind("\0" + abstract_name)
        abstract_server.listen(16)

        def answer() -> None:  # so that a proxy sees a server
            with contextlib.suppress(OSError):
                while True:
                    server.accept()[0].close()
        threading.Thread(target=answer, daemon=True).start()
        sleeper = subprocess.Popen(["sleep", "300"])
        stack.callback(sleeper.kill)
        main_side, terminal = os.openpty()
        stack.callback(os.close, main_side)
        stack.callback(os.close, terminal)
        shm = stack.enter_context(tempfile.NamedTemporaryFile(dir="/dev/shm", prefix="sandbox-probe-"))
        tmp = stack.enter_context(tempfile.NamedTemporaryFile(dir="/tmp", prefix="sandbox-probe-"))
        _same(Path(os.ttyname(terminal)))
        yield {"network": os.readlink("/proc/self/ns/net"), "port": server.getsockname()[1], "abstract": abstract_name, "pid": sleeper.pid,
               "started": Path(f"/proc/{sleeper.pid}/stat").read_text().rpartition(")")[2].split()[19],
               "terminal": os.ttyname(terminal), "shm": shm.name, "tmp": tmp.name, "identities": IDENTITIES}


def measure(checks: Checks) -> dict[str, Result]:
    """All at once: most of them wait for a refusal or an answer."""
    def one(check: Callable[[], Result]) -> Result:
        try:
            return check()
        except Exception as e:  # noqa: BLE001  one check that breaks must not hide the others
            return "BROKEN", repr(e)[:120]
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        return dict(zip(checks, pool.map(one, checks.values()), strict=True))


def compare(wrapper: list[str], checks: Checks, extra: Path | None, known: set[str]) -> int:
    with tempfile.TemporaryDirectory(prefix="sandbox-probe-", dir=Path.cwd()) as d:
        project = Path(d)
        shutil.copy(__file__, project / "probe.py")
        if extra:
            shutil.copy(extra, project / "extra.py")
        subprocess.run(["git", "init", "-q", d], check=False)
        os.chdir(project)
        with witnesses(project) as left:
            WITNESS.update(left)
            WITNESS["identities"] = _Any()  # the control records them
            outside = measure(checks)
            left |= {"identities": IDENTITIES, "devices": DEVICES}
            (project / "witness.json").write_text(json.dumps(left))
            command = [*wrapper, "python3", "probe.py", "--inside", *(["--extra", "extra.py"] if extra else [])]
            p = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300, check=False)
        os.chdir(project.parent)
    try:
        inside = json.loads(next(line for line in p.stdout.splitlines() if line.startswith("{")))
    except (StopIteration, ValueError):
        print(f"the wrapper ran nothing, exit {p.returncode}: {(p.stderr or p.stdout).strip()[-600:]}", file=sys.stderr)
        return 2
    bad = False
    for name in checks:
        (before, why_not), (now, why) = outside[name], inside[name]
        verdict = now if now in ("OPEN", "BROKEN") else "closed" if before == "OPEN" else "unknown"
        bad |= wrong(name, verdict, known)
        print(f"{name:19} {verdict:8} {why if verdict != 'unknown' else f'outside: {before}, {why_not}'}")
    return int(bad)


class _Any(dict[str, str]):
    """In the control, every file is the one that is there outside."""

    def get(self, key: str, default: Any = None) -> str:
        st = Path(key).stat()
        return f"{st.st_dev}:{st.st_ino}"


def names_in(file: Path) -> list[str]:
    return re.findall(r"^(?:-|\d+\.) `([a-z-]+)`", file.read_text(), re.MULTILINE)


def wrong(name: str, verdict: str, known: set[str]) -> bool:
    return verdict == "BROKEN" or (verdict == "OPEN" and name not in known)


def lists(files: list[Path], checks: Checks) -> int:
    named = [n for f in files for n in names_in(f)]
    errors = [f"{n}: in no list" for n in checks if n not in named]
    errors += [f"{n}: no such check" for n in dict.fromkeys(named) if n not in checks]
    errors += [f"{n}: listed {named.count(n)} times" for n in dict.fromkeys(named) if named.count(n) > 1]
    print(*errors, sep="\n", end="\n" if errors else "", file=sys.stderr)
    return int(bool(errors))


def main() -> int:
    argv, wrapper = sys.argv[1:], []
    if "--" in argv:
        at = argv.index("--")
        argv, wrapper = argv[:at], argv[at + 1:]
    parser = argparse.ArgumentParser(usage="probe.py [--extra FILE] [--open FILE] [--lists FILE...] [-- WRAPPER...]",
                                     description="What can a command reach from inside a sandbox?")
    parser.add_argument("--extra", type=Path, metavar="FILE", help="more checks")
    parser.add_argument("--open", type=Path, metavar="FILE", help="names the surfaces known to be open: these do not make it fail")
    parser.add_argument("--lists", type=Path, nargs="+", metavar="FILE", help="only check that these lists name each surface once")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    checks = CHECKS | (load(args.extra) if args.extra else {})
    known = set(names_in(args.open)) if args.open else set()
    if args.lists:
        return lists(args.lists, checks)
    if wrapper:
        return compare(wrapper, checks, args.extra, known)
    if args.inside:
        WITNESS.update(json.loads(Path("witness.json").read_text()))
        print(json.dumps(measure(checks)))
        return 0
    found = measure(checks)
    for name, (verdict, why) in found.items():
        print(f"{name:19} {verdict:8} {why}")
    return int(any(wrong(name, verdict, known) for name, (verdict, _) in found.items()))


if __name__ == "__main__":
    sys.exit(main())
