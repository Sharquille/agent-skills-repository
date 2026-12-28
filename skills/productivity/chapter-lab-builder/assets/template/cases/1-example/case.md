# The site that went quiet

sections: 5.8
objectives: 4.4 Alerting and monitoring
new exam: 4.4

## Complaint

"The website is down." That is all they said.

## Your job

1. Go to the client, in this window. The line will then start with `client:~#`: `./lab.sh shell client`
2. Try the site, `http://server`, with `curl`, a browser without a window: `curl http://server`
3. Go to the machine `server` with `ssh`: `ssh server`
4. See if the website's program, `nginx`, runs there. `ps` shows what runs. Send that to `grep` with a `|`, and it shows only the lines with that name: `ps | grep nginx`
5. Only your own command is in that list, so nobody answers visitors. Start the program. Its name is also the command: `nginx`
6. Type `exit` until your own computer's name is back. Then see if it worked: `./lab.sh check`

## Hints

1. Task 4: A line with `grep` in it is your own command, not the website.
2. Task 5: It says nothing when it starts. Look again, as in task 4: now there is a line with `nginx: master`.

## Afterwards

A connection that is refused at once means that the machine is there, but nobody is listening.

**In a real job:** say what you checked, not only that it works again.

**On the exam:** monitoring tells you that something is down. It doesn't tell you why.

## Ways

### Look, then start

When you don't know yet what is wrong.

- On **server**, see what runs: `ps | grep nginx`
- Start what is missing: `nginx`

### Without leaving the client

When ten servers have the same problem.

- On **client**, start it only if it doesn't run, and try the site: `ssh server 'pgrep nginx || nginx' && curl http://server`
