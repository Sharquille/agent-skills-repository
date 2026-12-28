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
4. Find out why nobody answers there, with `ps`, and repair it. The website's program is `nginx`.
5. Type `exit` until your own computer's name is back. Then see if it worked: `./lab.sh check`

## Hints

1. Is the program that answers visitors running? `ps | grep nginx`
2. Start it: `nginx`

## Afterwards

A connection that is refused at once means that the machine is there, but nobody is listening.

**In a real job:** say what you checked, not only that it works again.

**On the exam:** monitoring tells you that something is down. It doesn't tell you why.
