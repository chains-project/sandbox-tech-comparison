#!/bin/bash
# Make Claude Code's sandbox work on Ubuntu 26.04 (anthropics/claude-code#43454). Run as root:
#   ubuntu-26.04-bwrap.sh install GROUP   a copy of bwrap that only GROUP can run, its AppArmor profile, bwrapPath
#   ubuntu-26.04-bwrap.sh remove          undo all of it
# It turns no sandbox on. Rerun install after an update of the bubblewrap package: the copy does not follow it.
# Cost: members of GROUP can get capabilities inside a new user namespace, which stock Ubuntu refuses.
set -euo pipefail
umask 022 # root's umask may be 027, and every user's Claude Code must read what this writes
copy=/opt/claude-sandbox/bwrap
profile=/etc/apparmor.d/claude-bwrap
managed=/etc/claude-code/managed-settings.json

# set the managed setting sandbox.bwrapPath to $1, or drop it when $1 is empty; every other key is kept
set_path() {
  python3 -I - "$managed" "$1" <<'P'
import json, os, sys
path, value = sys.argv[1:]
d = json.load(open(path)) if os.path.exists(path) else {}
s = d.setdefault("sandbox", {})
s.pop("bwrapPath", None)
if value:
    s["bwrapPath"] = value
if not s:
    del d["sandbox"]
if d:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    os.chmod(os.path.dirname(path), 0o755)
    with open(path + ".new", "w") as f:
        json.dump(d, f, indent=2)
        f.write("\n")
    os.chmod(path + ".new", 0o644)
    os.replace(path + ".new", path)
elif os.path.exists(path):
    os.unlink(path)
P
}

case "${1:-}" in
install)
  group=${2:?usage: install GROUP}
  getent group "$group" >/dev/null
  install -d -o root -g root -m 755 "$(dirname "$copy")"
  install -o root -g "$group" -m 750 /usr/bin/bwrap "$copy"
  cat >"$profile" <<P
abi <abi/4.0>,
include <tunables/global>
profile claude-bwrap $copy flags=(unconfined) {
  userns,
}
P
  chmod 644 "$profile"
  apparmor_parser -r "$profile"
  set_path "$copy"
  ;;
remove)
  set_path ""
  if [ -e "$profile" ]; then
    apparmor_parser -R "$profile"
    /usr/bin/rm -- "$profile"
  fi
  if [ -e "$copy" ]; then /usr/bin/rm -- "$copy"; fi
  if [ -d "$(dirname "$copy")" ]; then rmdir -- "$(dirname "$copy")"; fi
  ;;
*)
  echo "usage: $0 install GROUP | remove" >&2
  exit 2
  ;;
esac
