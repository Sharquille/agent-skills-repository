# EVE-NG for a chapter lab

It is an extra: a live map, for a learner who should see the path between machines. The same
images and cases work in both places: `lab.sh` finds the machines by name,
whoever started them.

## Make the file

```bash
./lab.sh build
```

```bash
python3 <this skill>/scripts/make_eve_file.py <lab>
```

The first command must run where EVE-NG runs, which `lab.sh` does when the
computer has no Docker. The second writes `eve/<lab>.zip`. In EVE-NG's main list
the learner chooses Import, picks the zip, opens the lab and starts all machines.
Then `./lab.sh case 1` works as usual. A console window stays empty until they
press Enter once. Put these steps in
`eve/README.md`, next to the zip. The lab's own README links there in one
sentence, which says that people without EVE-NG miss only the map.

EVE-NG keeps changes when a machine stops, so `lab.sh` undoes them before each
case, in `/root`, `/home`, `/etc`, `/srv` and `/usr/local`. Then it runs
`/services.sh` again. Keep a case's changes inside those folders. No wipe needed.

## Prove it there

While the machines run in EVE-NG, `./lab.sh test` plays every case on them.

Look at the map too. The test can't see icons or names that cover each other. Open
one machine's window, press Enter and type a command.

Machines in EVE-NG keep the image they were made from. After you change the
`Dockerfile` or `files/`, they need a wipe to get the new one. That deletes what is
on them for good, so ask the learner first.

## What EVE-NG Pro does differently

Learned by trying it:

- Its Docker listens on `tcp://127.0.0.1:4243`, and there is no `docker compose`.
- It starts a program only by its full path: `["/bin/sh", "/start.sh"]`.
- It runs the lines starting with `ip ` in a machine's start file from outside the
  machine. Then it runs the whole file inside. That is why the file begins with
  `ip() { :; }`.
- A machine has no names for the others, so the start file fills `/etc/hosts`.
- Forwarding between networks is already on, so a Linux router works.
- It shows only images that are on the server under the exact name in the file.

## Real network equipment

Add a Cisco or other router only when the chapter is about its commands. It takes
a few GB of memory and minutes to start; a Linux router takes 64 MB. List what
the server has with `ls /opt/unetlab/addons/qemu /opt/unetlab/addons/iol/bin`,
never guess an image name, and place it with the `eve-ng-topology` skill.

A file is unproven until it was imported and `./lab.sh test` passed on its
machines. Until then, say so.
