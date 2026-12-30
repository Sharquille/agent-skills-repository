# Chapter 0: the example

Say in two sentences what you can do after this lab.

## Start

Open [the page with all the labs](../README.md#start), and choose this one there.

You can also do this lab in the terminal alone. Go to its folder, `ch00-example`, and type:

```bash
./lab.sh case 1
```

That starts case 1 and shows its tasks. For another case, change the number. Type `./lab.sh` alone to see every command.

`./lab.sh read` shows a short text about what the next version of the exam adds. It isn't on your exam.

| Case | You practise | Course section |
| --- | --- | --- |
| 1. The site that went quiet | Say it in a few words | 0.1 |

Say which sections have no case, and why.

## What it needs

Docker 28 or newer, about 100 MB of disk, and never more than 128 MB of memory. Without Docker on this computer, the lab runs on the server called `eve-ng` in your SSH settings. For another server: `LAB_SERVER=name ./lab.sh case 1`

## What it leaves behind

`./lab.sh stop` deletes the machines, and `./lab.sh remove` deletes the images too. If you forget, the machines stop by themselves after 8 hours. The lab has no connection to your network or the internet.
