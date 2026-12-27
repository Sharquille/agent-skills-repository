# Chapter 0: the example

Say in two sentences what you can do after this lab.

## Start

```bash
~/development/<course>-labs/ch00-example/lab.sh
```

That lists the cases and the few commands there are. Add `case 1` to start the first one, or `read` for a short text about what the next version of the exam adds. It isn't on your exam.

| Case | You practise | Your notes |
| --- | --- | --- |
| 1. The site that went quiet | Say it in a few words | 0.1 |

Say which sections have no case, and why.

## What it needs

Docker 28 or newer, about 100 MB of disk, and never more than 128 MB of memory. Without Docker on this computer, the lab runs on the server called `eve-ng` in your SSH settings. For another server: `LAB_SERVER=name ./lab.sh case 1`

## What it leaves behind

`./lab.sh stop` deletes the machines, and `./lab.sh remove` deletes the images too. If you forget, the machines stop by themselves after 8 hours. The lab has no connection to your network or the internet.
