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
