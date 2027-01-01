# Where a lab can run

Run this first. It only looks, at this computer and at the servers you name:

```bash
<this skill>/scripts/find_setup.sh eve-ng
```

Then take the first row that fits. The cases are the same everywhere, because
`lab.sh` finds each machine by its name, whoever started it.

| Found | Where the lab runs | What to do | Tried |
| --- | --- | --- | --- |
| Docker 28 or newer on this computer | Here | Nothing | On Linux |
| No Docker here, but on a server | On the server, over SSH | Nothing for `eve-ng`. For another: `LAB_SERVER=name ./lab.sh case 1` | Yes |
| EVE-NG Pro | **Hybrid:** EVE-NG draws the map and starts the machines, `lab.sh` runs the cases on them | `eve-ng.md`, when the chapter is about the path between machines | Yes |
| The chapter is about Cisco's commands, and the learner has Cisco's switch or router image and a Linux server with `/dev/kvm` | On that server, as one of the lab's machines. EVE-NG isn't needed | "A case on a Cisco switch or router" below | Yes, with IOSvL2 and IOSv |
| Only a program for virtual machines: VirtualBox, VMware, UTM, Parallels, Multipass, Lima, Proxmox, KVM | In one Linux virtual machine with Docker, 2 GB of memory and an SSH name. It counts as a server | `LAB_SERVER=name`. Ask before you make the machine or install anything | No |
| GNS3 or containerlab | They start Docker machines too, so `lab.sh` may find them. Without a map it is a normal Docker lab | Try one case before you promise it | No |
| EVE-NG Community, Podman | It has no Docker machines; Podman is not Docker | Use another row | No |

`./lab.sh where` tells the learner which one it is, and if the machines run in
Docker or in EVE-NG.

## A case on Windows

Some subjects are done with a mouse in real life, such as certificates, accounts and
Event Viewer. `lab.sh` can show the screen of a real Windows in the learner's browser:
the first and only machine in `machines` then ends with `+windows`, and the first task of
each case ends with `./lab.sh screen`.

- The learner needs their own Windows Server, as a `.qcow2` disk, on a server with
  `/dev/kvm`. Ask before you copy it, and only read the original. Never put a part of
  Windows in the lab's folder.
- `~/windows-labs` on that server has the prepared disk and its saved state, signed in
  with an account of the lab's own. Every start is a new layer over that, so it takes
  seconds and nothing is kept. Never ask for the learner's password.
- All Windows labs use that one prepared disk. Put what more than one case needs in it,
  such as a domain with a few invented people, and let `break.sh` do the rest. Making it
  takes minutes; a case must start in seconds.
- Windows runs alone, because it needs 4 GB. `lab.sh` stops the other labs before it
  starts, stops Windows when another lab starts, and refuses when less than 6 GB is free.
  Windows also stops by itself: after 8 hours, or an hour after its screen was closed.
- The machine shows the screen in the socket `/screen/screen.sock`. `lab.sh screen` brings
  that to the learner's computer over SSH, so Windows has no open port. It has no way out.
- The tasks say where to click, with the words on the screen in **bold**. What the learner
  has to find stays theirs, as in every case. Click through it yourself before you hand it
  over: `play.py` can't do that. Fields that keep an old value, boxes that must be
  scrolled and names that differ between two windows are only noticed that way.
- Put it in a lab of its own, such as `ch03-windows`, so the chapter's other cases don't
  need Windows.

## A case on a Cisco switch or router

`assets/cisco/switch.py` runs the learner's own image in one of the lab's machines.
The line in `machines` ends with `+cisco`, and `./lab.sh shell sw1` is the console cable.

- The learner needs the image, IOSvL2, on a server with `/dev/kvm`. `~/cisco-labs/switch.qcow2`
  on that server is the file or a link to it. The labs only read it. Cisco doesn't allow
  anyone to pass it on, so never copy it into a lab's folder or a repository.
- Copy `switch.py` to the lab's `files/`, and give the machine 900 MB. It uses 200 to 400. The
  Dockerfile's target needs `python3 qemu-img qemu-system-x86_64 zstd`, the links `console`
  and `ios` to `/switch.py`, and `exec console` in `/etc/profile.d/lab.sh`.
- The first start takes about a minute. Then the lab keeps the started switch in a Docker
  volume, and each case starts from that in a second. `./lab.sh remove` deletes the volume.
- The switch begins as new, without a startup configuration. `break.sh`, `check.sh` and
  `solve.sh` use `on sw1 'ios "configure terminal" "hostname SW1" end'`. That goes through
  the auxiliary port, so the learner's window shows nothing of it, and the check works
  whatever they do there. In `line aux 0` they see `privilege level 15`: if a case shows that
  part, say that it's the lab's.
- `show running-config` has each setting of now, and `show startup-config` what survives a
  power cut. Check both.
- The machine's networks are its ports, in the order of their addresses. Docker lets each
  network have its own addresses only. If it doesn't matter who is on which port, the machines
  of one office share one cable. If it does, give each machine its own network, such as
  `port3=10.7.13.11`, and let its start script change that to an address in the office.
- `on sw1 'cable 3 out'` pulls the cable out of Gi0/3, and `in` puts it back. The switch then
  says `notconnect`, and the computer notices too. The link for it is `cable` to `/switch.py`.
- Speed and duplex can be set, but a wrong one doesn't stop anything on this switch. So that
  can't be a fault.
- After `no shutdown` a port waits about 30 seconds, because of spanning tree. An office has
  `spanning-tree portfast edge default` for that, and so should `break.sh`.
- A message of the switch can land in the middle of the learner's line. Say once that Enter
  gives a clean line. `reload` takes 40 seconds.
- In `play.txt`, a line with only `&` is Enter, and `unplug` ends the cable.

For a router, the image is IOSv, in `~/cisco-labs/router.qcow2`. Name the target `router` in the
Dockerfile, with `ENV CISCO=router`, and use the same `switch.py`. What is different:

- Give it 700 MB. It uses about 280. The first start takes 100 seconds.
- Each cable in `machines` is a port, in the order of its address. Use the router's own address
  there, such as `one=10.7.1.1`. Docker then knows its name, and the router gets it from `ios`.
- A new router has no address, and all its ports are off. It asks whether it should set itself up.
  `switch.py` says no.
- After `no shutdown`, a port says `down` for a second or two. Say so in the text.
- In a case with two owners of one address, a machine asks for its router again when its own entry
  is old, and the router learns from that question. The fault then repairs itself, now and then.
  Give the real owner a permanent entry in `break.sh`: `ip neigh replace ... nud permanent`.
- For IPv6, put `+ipv6` behind a machine, and let `break.sh` give it its addresses with `nodad`.
  A machine with `+slaac` can also make its own address from the router's offer.
  On the router, `ipv6 nd ra suppress all` keeps it from handing out more.
- Linux takes the second address of a network away together with the first one. So a learner who
  replaces an address deletes the old one first, and then sets the default gateway again.
- IOSv 15.9(3)M2 has no SSH: `show ip ssh` and `crypto key` don't exist. So a case about SSH needs the
  switch. IOSvL2 has it, and the keys survive a power cut after `write memory`.

More facts that cost time:

- For a switch and a router in one lab, give the second target `ENV CISCO_NUMBER=2`. Otherwise
  both have the same MAC addresses. Together they use about 1.7 GB. Such a
  lab may have six machines instead of five.
- Today's SSH program refuses the switch until `~/.ssh/config` allows `+ssh-rsa` and
  `+diffie-hellman-group14-sha1` for its address. `ssh-keyscan` ignores that file.
- CDP and DTP use the same destination address. Without `switchport mode access` and
  `switchport nonegotiate`, a port isn't silent after `no cdp enable`. With `no cdp run`, the
  switch passes on the CDP messages of others. So a check must look at who sends.
- BusyBox's `timeout 13 tcpdump -c 1 ...` also succeeds when nothing came. Look at the output.
- To see packets at their real size in a recording, `ip link set dev eth0 gso_max_segs 1` on the sender.
- A computer that asks for an address with `udhcpc` can't replace Docker's `/etc/resolv.conf`.
  Change `mv` to `cat` in `/usr/share/udhcpc/default.script`.

## Before you choose

- **One place at a time.** While the lab runs in EVE-NG, `lab.sh` uses those
  machines and starts none of its own.
- **Memory.** Compare what is free with the sum in the lab's `machines` file. A
  virtual router needs a few GB more.
- **Processor.** The images are built where they run, for that processor. Say so if a
  lab was only tested on another kind (`x86_64` or `arm64`).
- **Never move a lab to a new place by installing something** without asking.
- "Tried: No" means that nobody tested it. Tell the learner that, and test one case
  before you hand it over.
