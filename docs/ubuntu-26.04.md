# Sandboxes that use bubblewrap, on Ubuntu 26.04

Claude Code's sandbox, and the same as a separate tool, [sandbox-runtime](https://github.com/anthropics/sandbox-runtime), start no command on a stock
Ubuntu 26.04 ([output](../evidence/ubuntu-26.04-bwrap.txt), [claude-code#43454](https://github.com/anthropics/claude-code/issues/43454)):

```
apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; …): Permission denied
```

Ubuntu's AppArmor profile `bwrap-userns-restrict` takes capabilities away from what `bwrap` starts, and the helper `apply-seccomp` needs them.

## What to avoid

`network.allowAllUnixSockets: true` needs no root, but drops the filter on sockets: a command then reaches D-Bus and Docker, which run anything outside
the sandbox.

## What works, with root once

[`ubuntu-26.04-bwrap.sh`](ubuntu-26.04-bwrap.sh) `install GROUP` makes a copy of `bwrap` that only GROUP can run, gives it an AppArmor profile, and names it
in Claude Code's managed settings, `sandbox.bwrapPath`. For sandbox-runtime, name it in the settings: `"bwrapPath": "/opt/claude-sandbox/bwrap"`.

- Cost: the members of GROUP can get capabilities in a new user namespace, which stock Ubuntu refuses.
- Run it again after an update of the bubblewrap package: the copy does not follow.
- `remove` undoes it.

Another way, not tested by us: [EddyPronk's wrapper](https://github.com/EddyPronk/claude-code-bwrap-workaround).
