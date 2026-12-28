# The site that went quiet

sections: 5.8
objectives: 4.4 Alerting and monitoring
new exam: 4.4

## Complaint

"The website is down." That is all they said.

## Your job

1. Go to the client, in this window. The line will then start with `client:~#`: `./lab.sh shell client`
2. Try the site: `curl http://server`
3. Go to the server: `ssh server`
4. Find out why nobody answers there, and repair it. The website's program is `nginx`, and `ps` shows what runs.
5. Type `exit` until your own computer's name is back. Then see if it worked: `./lab.sh check`

## Hints

1. Task 4: Is the program that answers visitors running? Only this line of your own may appear: `ps | grep nginx`
2. Task 4: Nobody started it. Its name is also the command: `nginx`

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
