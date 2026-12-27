# Checking the settings isn't starting the program.
answer=""
on server 'nginx -t' 2>/dev/null
