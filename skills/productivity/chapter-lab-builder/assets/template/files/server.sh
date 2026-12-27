# Puts the services in their first state, however often it runs.
nginx -s stop 2>/dev/null
while pidof nginx >/dev/null; do sleep 0.1; done
nginx
