# Related work

Read at abstract, README or search-summary level only. Read the source before citing one.

## Staging and rollback

- [try](https://github.com/binpash/try): runs a command in an overlay, shows its effects, asks whether to commit
- [YoloFS](https://arxiv.org/abs/2604.13536): stages an agent's changes until the user commits, with snapshots for self-correction
- [Cordon](https://arxiv.org/abs/2606.17573): task-level transactions, with external actions held in an outbox
- [Lancet](https://arxiv.org/abs/2612.19986): undoes only the effects related to chosen files
- [DeltaBox](https://arxiv.org/abs/2605.22781): fast checkpoint and rollback of files and processes
- [AgentFS](https://arxiv.org/abs/2612.33321): microVM file system with rollback; external effects stay out of reach
- [Aegis OS](https://arxiv.org/abs/2611.08516): copy-on-write shadow trees, merge and session leases
- [Fault-tolerant sandboxing](https://arxiv.org/abs/2512.12806): each tool call as an atomic operation, by snapshots

## Observing

- [AgentSight](https://arxiv.org/abs/2508.02736): links an agent's intent to its system calls through eBPF; needs root
