#!/bin/bash
# A clean Ubuntu 26.04 VM for the measurements. Needs KVM, qemu, and the cloud image beside it. ssh: port 2226 of 127.0.0.1, key ./key
set -euo pipefail
cd "$(dirname "$0")"
[ -f key ] || ssh-keygen -q -t ed25519 -N '' -C vm -f key
sed "s|@KEY@|$(cat key.pub)|" user-data.in > seed/user-data
[ -f disk.qcow2 ] || qemu-img create -q -f qcow2 -b ubuntu-26.04-server-cloudimg-amd64.img -F qcow2 disk.qcow2 30G
exec qemu-system-x86_64 -enable-kvm -cpu host -smp 6 -m 10240 -display none -serial file:console.txt \
  -nic user,model=virtio,hostfwd=tcp:127.0.0.1:2226-:22 \
  -drive file=disk.qcow2,if=virtio -drive if=virtio,format=raw,readonly=on,file.driver=vvfat,file.dir=seed,file.label=CIDATA \
  -device qemu-xhci -device usb-tablet -audiodev none,id=a -device intel-hda -device hda-duplex,audiodev=a
