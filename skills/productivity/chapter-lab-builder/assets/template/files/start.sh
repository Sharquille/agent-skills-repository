#!/bin/sh
# Starts the machine's services. Then it waits, and stops by itself after
# LAB_SECONDS. EVE-NG doesn't set that, because there you stop the machines.
/usr/sbin/sshd
[ ! -f /services.sh ] || . /services.sh
touch /ready
trap exit TERM
sleep "${LAB_SECONDS:-infinity}" & # in the background, so this shell clears away programs that ended
wait
