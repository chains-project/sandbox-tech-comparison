#!/bin/bash
# Plain bubblewrap, a policy written by hand: system read only, empty home, this directory writable, the network of the host.
exec bwrap --unshare-all --share-net --new-session --die-with-parent --clearenv --setenv PATH /usr/bin:/bin --setenv HOME "$HOME" \
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --ro-bind /etc /etc \
  --ro-bind-try /run/systemd/resolve /run/systemd/resolve --proc /proc --dev /dev --tmpfs /tmp --tmpfs "$HOME" \
  --bind "$PWD" "$PWD" --chdir "$PWD" -- "$@"
