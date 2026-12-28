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
| EVE-NG Pro, and the chapter is about router commands | **Hybrid with a virtual router** beside the lab's machines | "Real network equipment" in `eve-ng.md` | Not with these labs |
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
