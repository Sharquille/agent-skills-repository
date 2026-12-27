#!/bin/sh
# find_setup.sh [server ...]: what can a lab run on? It only looks and changes nothing.
# It looks at this computer, and over SSH at each server you name (or at eve-ng).
set -u
look='
has() { command -v "$1" >/dev/null 2>&1; }
app() { [ -d "/Applications/$1.app" ]; }
found() { echo "  $1"; }
echo "  $(uname -s) on $(uname -m), $(getconf _NPROCESSORS_ONLN) processors, $(df -Pk / | awk "NR == 2 { print int(\$4 / 1048576) }") GB of disk free"
if [ -r /proc/meminfo ]; then found "$(awk "/MemAvailable/ { print int(\$2 / 1024) }" /proc/meminfo) MB of memory free"; fi
best=""
for at in "${DOCKER_HOST:-}" tcp://127.0.0.1:4243; do
	version=$(DOCKER_HOST=$at docker version -f "{{.Server.Version}}" 2>/dev/null) || continue
	[ -n "$version" ] || continue
	[ "${version%%.*}" -ge 28 ] 2>/dev/null && best=docker && found "DOCKER $version, answers" || found "docker $version, too old: a lab needs 28"
	break
done
[ -n "$best" ] || ! has docker || found "docker is installed but no usable one answers"
[ ! -d /opt/unetlab ] || { eve=$(dpkg-query -W -f "\${Version}" eve-ng-pro 2>/dev/null) && found "EVE-NG Pro $eve" || found "EVE-NG Community"; }
! has gns3server || found "GNS3 server"
! app GNS3 || found "GNS3"
! has containerlab || found "containerlab"
! has podman || found "Podman"
! has qm || found "Proxmox"
! has virsh || found "libvirt (KVM)"
! has VBoxManage || found "VirtualBox"
! has vmrun && ! app "VMware Fusion" || found "VMware"
! has prlctl || found "Parallels"
! has utmctl && ! app UTM || found "UTM"
! has multipass || found "Multipass"
! has limactl || found "Lima"
! has vagrant || found "Vagrant"
[ ! -e /dev/kvm ] || found "can run virtual machines (KVM)"
'
echo "This computer"
sh -c "$look"
[ $# -gt 0 ] || set -- "${LAB_SERVER:-eve-ng}"
for server; do
	echo "Server $server"
	ssh -o BatchMode=yes -o ConnectTimeout=8 "$server" sh -s <<-END || echo "  can't be reached without a password"
	$look
	true
	END
done
