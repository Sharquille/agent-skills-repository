#!/bin/sh
# A small practice lab. Type ./lab.sh to see what it can do.
set -eu
cd "$(dirname "$0")"
lab=$(basename "$PWD") mark=chapter-lab=$(basename "$PWD")
case $lab in *[!a-z0-9-]*) echo "The lab's folder may only have small letters, digits and dashes in its name." >&2; exit 1 ;; esac

# The command as you can type it in any folder, such as ~/labs/ch03/lab.sh
me=${LAB_ME:-${LAB_SERVER:+LAB_SERVER=$LAB_SERVER }$(echo "$PWD/lab.sh" | sed "s|^$HOME/|~/|")}

help() {
	cat <<-END
	$(sed -n 's/^# //p' README.md | head -1)

	Type  $me  and then one of these:

	  case 1        start a case, always from a clean lab
	  $(entrance)  $([ "$(entrance)" = screen ] && echo 'open Windows in your browser' || echo 'go to a machine')
	  hint          one more hint. For one task, such as task 3: hint 3
	  show 3        what to type for task 3, in full
	  check         did it work? If the case asks a question: check ANSWER
	  ways          other ways to do the case that you solved last. For case 2: ways 2
	  wireshark     open the recording of this case in Wireshark, on your own computer
	  where         where does this lab run, and is it running now?$([ ! -f reading.md ] || printf '\n  read          short reading: what the next version of the exam adds')
	  stop          stop the lab and delete its machines
	  remove        delete its images too
	  build         only make the images, for EVE-NG

	$(for file in cases/*/case.md; do echo "  $(number "$file")  $(sed -n 's/^# //p' "$file" | head -1)"; done)
	END
	[ ! -f ../page.sh ] || printf '\nOr use the page for all labs:\n     %s/page.sh\n' "$(dirname "$(dirname "$me")")"
}
each() { sed 's/#.*//; /^[[:space:]]*$/d' machines; }
first() { each | awk 'NR == 1 { print $1 }'; }
entrance() { each | awk 'NR == 1 { print / \+windows/ ? "screen" : "shell " $1 }'; } # how the learner gets to it
number() { basename "$(dirname "$1")" | cut -d- -f1; }
# part <heading> prints one part of the case's text. A command at the end of a line
# gets a line of its own, so it is easy to copy. "Your job" leaves out the commands that
# the learner should try alone first, unless "all" comes after it. See show below.
part() {
	awk -v want="## $1" -v hide="$([ "$1${2:-}" != 'Your job' ] || echo 1)" -v me="$me" '/^## / { on = $0 == want; next } !on || !(seen = seen || /./) { next }
		sub(/^### /, "") { $0 = ++count ". " $0 }
		{ gsub(/\*\*/, ""); gsub(/\.\/lab\.sh/, me) }
		hide && match($0, /: `[^`]+`$/) && $0 !~ /: `[^ `]+`$/ && index(substr($0, RSTART + 3), me) != 1 {
			$0 = substr($0, 1, RSTART - 1)
			$0 = $0 (/(^|[.?!] )(What|Which|Whose|Who|Where|Why|How|Do|Does|Did|Is|Are|Has) [^.?!]*$/ ? "?" : ".")
			gsub(/,? in place of [A-Z]+( and [A-Z]+)?/, "")
		}
		match($0, /: `[^`]+`$/) { $0 = substr($0, 1, RSTART) "\n     " substr($0, RSTART + 3, RLENGTH - 4) }
		{ print }' "$dir/case.md"
}

# The reading needs no machines, so it comes first.
if [ "${1:-}" = read ]; then
	[ -f reading.md ] || { echo "This lab has no reading."; exit 0; }
	sed -E 's/\*\*//g; s/\[([^]]+)\]\(([^)]+)\)/\1 (\2)/g' reading.md | fold -s -w 90 | less -FX
	exit
fi
# So do the ways to do a case, but only when it is solved: see note() for what is in .progress.
if [ "${1:-}" = ways ]; then
	number=$(awk -v this="${2:-}" '$7 && !$2 && (this == "" ? $5 > last : $1 == this) { last = $5; n = $1 } END { print n }' .progress 2>/dev/null) || :
	[ -n "$number" ] || { echo "First solve the case. Then this shows other ways to do it."; exit 1; }
	dir=$(echo cases/"$number"-*)
	part Ways
	exit
fi
# Wireshark runs on this computer, wherever the lab is. It gets a copy of the file that the case
# names, as in "recording: client wire.pcap". Without a keyboard, because ssh changes the file if it has one.
if [ "${1:-}" = wireshark ]; then
	number=$(awk '$4 > last { last = $4; n = $1 } END { print n }' .progress 2>/dev/null) || :
	set -- $(sed -n 's/^recording: //p' cases/"${number:-0}"-*/case.md 2>/dev/null)
	[ $# = 2 ] || { echo "The case that you started last has no recording."; exit 1; }
	file=$(mktemp -d)/$2
	./lab.sh copy "$1" "$2" </dev/null >"$file"
	if open -a Wireshark "$file" 2>/dev/null; then :
	elif command -v wireshark >/dev/null; then wireshark "$file" >/dev/null 2>&1 &
	else
		printf 'Wireshark is not on this computer. It is free: https://www.wireshark.org\nThen open this file with it: %s\nOr read the recording in the lab, with tcpdump.\n' "$file"
		exit 1
	fi
	echo "The recording is open in Wireshark."
	exit
fi

# quote <word> makes it safe to send to the shell on the server.
quote() { printf "'%s'" "$(printf %s "$1" | sed "s/'/'\\\\''/g")"; }
unreachable() {
	echo "I can't reach the server $server. Start Docker on this computer, or name a server that has it: LAB_SERVER=name ${me#LAB_SERVER=* } $1" >&2
	exit 1
}

# Where the lab runs: on LAB_SERVER if you name one, else with the Docker on this
# computer, else on the server eve-ng. LAB_PLACE is set once we are on the server.
if [ $# -gt 0 ]; then
	eve=tcp://127.0.0.1:4243 server=${LAB_SERVER:-} # EVE-NG keeps its Docker at that address
	case $server in -* | *[!A-Za-z0-9@._-]*) echo "LAB_SERVER must be the name of a server, as in: ssh name" >&2; exit 1 ;; esac
	if [ -n "$server" ] || docker ps >/dev/null 2>&1; then :
	elif DOCKER_HOST=$eve docker ps >/dev/null 2>&1; then export DOCKER_HOST=$eve
	elif [ -n "${LAB_PLACE:-}" ]; then echo "Docker doesn't answer on $LAB_PLACE." >&2; exit 1
	else
		server=eve-ng
		! command -v docker >/dev/null || echo "Docker is on this computer but isn't running, so I try the server $server." >&2
	fi
	if [ -n "$server" ]; then
		words="" tty="" there=chapter-labs/$lab keep=""
		for word; do words="$words $(quote "$word")"; done
		words="LAB_ME=$(quote "$me") LAB_PLACE='the server $server' $there/lab.sh $words"
		if [ "$1" = where ]; then # it only looks, so it sends nothing
			ssh -q -o ConnectTimeout=8 "$server" "if [ -f $there/lab.sh ]; then $words; else echo \"This lab runs on the server $server. Its machines aren't running.\"; fi" && status=0 || status=$?
			[ $status != 255 ] || unreachable where
			exit $status
		fi
		if [ "$1" = screen ]; then
			# It is a web page, in a socket on the server that only you can open. SSH brings that to this
			# computer, for the browser. SSH ends by itself, soon after the learner closes the tab.
			socket=$(ssh -q -o ConnectTimeout=8 "$server" "if [ -f $there/lab.sh ]; then $words; else echo 'Start a case first.' >&2; exit 1; fi") && status=0 || status=$?
			[ $status != 255 ] || unreachable screen
			[ $status = 0 ] || exit $status
			for port in 8121 8122 8123 8124 8125 8126 8127 8128 8129; do
				ssh -q -f -o ExitOnForwardFailure=yes -L "127.0.0.1:$port:$socket" "$server" 'sleep 20' </dev/null >/dev/null 2>&1 || continue
				open "http://127.0.0.1:$port/" 2>/dev/null || xdg-open "http://127.0.0.1:$port/" 2>/dev/null || :
				echo "Windows opens in your browser, at http://127.0.0.1:$port/"
				exit
			done
			echo "Windows is open too often already. Close some of its tabs." >&2
			exit 1
		fi
		[ ! -t 0 ] || tty=-t
		ssh -o ConnectTimeout=8 "$server" "mkdir -p $there" || unreachable "$1"
		# Only what changes the progress takes it along, and brings it back.
		case $1 in case | hint | show | check) ;; *) keep="--exclude .progress" ;; esac
		rsync -a --delete --exclude '.now*' --exclude .answer --exclude .lock --exclude '.progress.*' --exclude eve $keep ./ "$server:$there/"
		ssh -q $tty "$server" "$words" && status=0 || status=$?
		case $1 in case | hint | show | check) rsync -aI "$server:$there/.progress" ./ 2>/dev/null || true ;; esac
		exit $status
	fi
fi

# One thing at a time, because the page and a Terminal can ask at the same moment. The
# lock has the number of the program that holds it, so one that was left behind is seen.
lock() {
	tries=0
	until ln -s $$ .lock 2>/dev/null; do
		holder=$(readlink .lock) || continue
		if ! kill -0 "$holder" 2>/dev/null; then rm -f .lock; continue; fi
		tries=$((tries + 1))
		[ $tries -lt 20 ] || { echo "This lab is still busy. Try again in a moment." >&2; exit 1; }
		sleep 0.5
	done
	trap 'rm -f .lock' EXIT
	trap 'exit 1' HUP INT TERM
}

# box <machine> finds its container, whether Docker or EVE-NG started it. Another lab's
# machine may disappear between the two questions, so that message is hidden.
box() {
	running=$(docker ps -q)
	found=$([ -z "$running" ] || docker inspect -f '{{.Config.Hostname}} {{.Config.Image}} {{.Id}}' $running 2>/dev/null |
		awk -v name="$1" -v image="$lab-" '$1 == name && index($2, image) == 1 { print $3; exit }')
	[ -n "$found" ] || { echo "$1 isn't running. Start a case first, such as: $me case 1" >&2; return 1; }
	echo "$found"
}
# on <machine> <command> runs a command there.
on() { where=$(box "$1") && shift && docker exec "$where" sh -c "$*"; }
# record <machine> <file> [filter] keeps what passes its network card while the learner works, for Wireshark.
# It ends with the machine, or after 5000 messages.
record() {
	on "$1" "pkill tcpdump; rm -f $2; tcpdump --immediate-mode -U -i eth0 -c 5000 -w $2 ${3:-not ip6} >/dev/null 2>&1 &
		timeout 5 sh -c 'until [ -s $2 ]; do sleep 0.1; done'" || { echo "$1 can't record. Does its image have tcpdump?" >&2; exit 1; }
}
# want <words> <command> is one thing that must be true when the case is solved.
want() {
	words=$1
	shift
	if "$@" >/dev/null 2>&1; then echo "  ok       $words"; else echo "  not yet  $words"; missing=1; fi
}
# in_eve [-a] is true if EVE-NG runs machines of this lab. With -a, stopped ones count.
in_eve() {
	ids=$(docker ps -q "$@")
	[ -n "$ids" ] && docker inspect -f '{{.Config.Image}} {{.Name}}' $ids 2>/dev/null |
		awk -v lab="$lab-" 'index($1, lab) == 1 && index($2, "/" lab) != 1 { found = 1 } END { exit !found }'
}

stop() {
	old=$(docker ps -aq --filter "label=$mark" --filter "name=^$lab-")
	[ -z "$old" ] || docker rm -f $old >/dev/null
	old=$(docker network ls -q --filter "label=$mark")
	[ -z "$old" ] || docker network rm $old >/dev/null
}

# alone keeps Windows by itself, because it needs much more of the server than all other labs
# together: before it starts, the other labs stop, and it stops before another lab starts.
# EVE-NG's machines have other names, so they stay.
alone() {
	for other in $(docker ps -a --filter label=chapter-lab --format '{{.Label "chapter-lab"}} {{.Names}} {{.Image}}' |
		awk -v lab="$lab" -v all="$([ "$(entrance)" = screen ] && echo 1)" '$1 != lab && index($2, $1 "-") == 1 && (all || $1 ~ /-windows$/) { print $1 }' | sort -u); do
		echo "Stopping $other, because Windows runs alone."
		(lab=$other mark=chapter-lab=$other; stop)
	done
	[ "$(entrance)" = screen ] || return 0
	free=$(awk '/^MemAvailable/ { print int($2 / 1024) }' /proc/meminfo)
	[ "$free" -ge 6000 ] || { echo "Windows needs 6000 MB of free memory, and ${LAB_PLACE:-this computer} has $free. Stop something else there first." >&2; exit 1; }
}

build() {
	for image in $(each | awk '{ print $2 }' | sort -u); do
		said=$(docker build -q --build-arg "lab=$lab" --label "$mark" --target "$image" -t "$lab-$image:1" . 2>&1) || { echo "$said" >&2; exit 1; }
	done
}

# start makes new machines. The networks have no way in or out. Each machine has a
# limit on memory, processor, programs and log, and stops by itself after 8 hours.
start() {
	version=$(docker version -f '{{.Server.Version}}')
	[ "${version%%.*}" -ge 28 ] || { echo "This lab needs Docker 28 or newer. Here is $version." >&2; exit 1; }
	[ "$(entrance)" != screen ] || [ -f "$HOME/windows-labs/server.state" ] || { echo "The Windows for this lab isn't on ${LAB_PLACE:-this computer} yet. README.md says how to make it." >&2; exit 1; }
	patience=100
	for image in $(each | awk '/ \+cisco/ { print $2 }' | sort -u); do
		patience=500 # without a saved state, a Cisco machine needs a minute
		[ -f "$HOME/cisco-labs/$image.qcow2" ] && [ -e /dev/kvm ] || { echo "The Cisco $image for this lab isn't on ${LAB_PLACE:-this computer} yet. README.md says what to do." >&2; exit 1; }
	done
	stop
	alone
	build
	names=$(each | awk '{ for (i = 4; i <= NF; i++) if ($i ~ /^[a-z0-9]+=[0-9]/ && $i !~ /^via=/) { sub(/.*=/, "", $i); printf "--add-host %s:%s ", $1, $i; break } }')
	each | awk '{ for (i = 4; i <= NF; i++) if ($i ~ /=/ && $i !~ /^via=/) print $i }' | sed 's/\.[0-9]*$//' | sort -u | tr = ' ' | while read -r cable net; do
		docker network create --internal --label "$mark" --subnet "$net.0/24" --gateway "$net.254" \
			-o com.docker.network.bridge.gateway_mode_ipv4=isolated "$lab-$cable" >/dev/null
	done
	each | while read -r name image memory rest; do
		rights="" via="" first=1 six=""
		for word in $rest; do
			case $word in
			+router) rights="--cap-add NET_ADMIN --sysctl net.ipv4.ip_forward=1" ;;
			+address) rights="--cap-add NET_ADMIN" ;;
			+ipv6) six=",\"driver-opt=com.docker.network.endpoint.sysctls=net.ipv6.conf.IFNAME.disable_ipv6=0,net.ipv6.conf.IFNAME.accept_ra=0\"" ;; # for break.sh to give it addresses
			+slaac) six=",\"driver-opt=com.docker.network.endpoint.sysctls=net.ipv6.conf.IFNAME.disable_ipv6=0,net.ipv6.conf.IFNAME.accept_ra=1\"" ;; # the same, and it takes what a router offers
			+cisco)
				docker volume create --label "$mark" "$lab-$image" >/dev/null # the started machine, so the next case is there at once
				rights="--cap-add NET_ADMIN --device /dev/kvm --device /dev/net/tun --volume $(readlink -f "$HOME/cisco-labs/$image.qcow2"):/cisco.qcow2:ro --volume $lab-$image:/saved"
				;;
			+windows) rights="--device /dev/kvm --cpus 4 --volume $HOME/windows-labs:/windows:ro --volume $HOME/windows-labs/screen:/screen" ;;
			via=*) via=${word#via=} ;;
			esac
		done
		for word in $rest; do
			case $word in via=* | +*) continue ;; esac
			cable=$lab-${word%%=*} address=${word#*=}
			if [ $first = 1 ]; then
				docker create --init --label "$mark" --name "$lab-$name" --hostname "$name" $names \
					--memory "${memory}m" --memory-swap "${memory}m" --cpus 1 --pids-limit 200 $rights \
					--log-driver json-file --log-opt max-size=1m --log-opt max-file=1 \
					-e LAB_SECONDS=28800 --network "name=$cable,ip=$address$six" "$lab-$image:1" >/dev/null
				first=0
			else
				docker network connect --ip "$address" "$cable" "$lab-$name"
			fi
		done
		docker start "$lab-$name" >/dev/null
		[ -z "$via" ] || docker exec --privileged "$lab-$name" ip route replace default via "$via"
	done
	for name in $(each | awk '{ print $1 }'); do
		tries=0
		until on "$name" 'test -f /ready'; do
			tries=$((tries + 1))
			[ $tries -lt $patience ] || { echo "$name doesn't start:" >&2; docker logs --tail 5 "$lab-$name" >&2; exit 1; }
			sleep 0.2
		done
	done
}

# renew puts the machines in EVE-NG back as they came, so each case starts clean
# there too. What EVE-NG itself changed in /etc stays.
renew() {
	folders="root home etc srv usr/local" keep="etc/profile etc/hosts etc/hostname etc/resolv.conf"
	for name in $(each | awk '{ print $1 }'); do
		where=$(box "$name")
		docker diff "$where" | sed -n -E "s#^A (/($(echo $folders | tr ' ' '|'))/.*)#\1#p" | tr '\n' '\0' |
			docker exec -i "$where" xargs -0 -r rm -rf
		fresh=$(docker create "$(docker inspect -f '{{.Image}}' "$where")") # the image it came from, not a newer one
		for folder in $folders; do
			docker cp -q "$fresh:/$folder" - | docker exec -i "$where" tar -xf - -C "/$(dirname "$folder")" $(printf -- '--exclude %s ' $keep)
		done
		docker rm "$fresh" >/dev/null
		docker exec "$where" sh -c '[ ! -f /services.sh ] || . /services.sh'
	done
}

# begin <number> puts case <number> in a clean lab.
begin() {
	dir=$(echo cases/"$1"-*)
	[ -f "$dir/case.md" ] || { echo "There is no case $1. Type $me for the list." >&2; exit 1; }
	begun=$1
	rm -f .now .answer
	if in_eve; then stop && renew; else start; fi
	[ ! -f "$dir/break.sh" ] || . "./$dir/break.sh"
	echo "$begun 0" >.now # last, so a case that wasn't set up completely can't be checked
}
now() {
	[ -f .now ] || { echo "Start a case first, such as: $me case 1" >&2; exit 1; }
	read -r number hints <.now
	dir=$(echo cases/"$number"-*)
}
# note started|help|solved keeps the learner's progress in .progress, one line per case:
# case, open (1 = started and not solved since), the help that was shown (hints 1 and 3 and
# the command of task 2 are 1,3,c2, and 0 is none), started, solved, how often it helped, times solved.
note() {
	[ -f .progress ] || : >.progress
	awk -v this="$number" -v what="$1" -v count="${2:-0}" -v now="$(date +%s)" '
		$1 != this { print; next }
		{ open = $2; hints = $3; started = $4; solved = $5; needed = $6; times = $7 }
		END {
			if (what == "started") { open = 1; hints = 0; started = now }
			if (what == "help") hints = count
			if (what == "solved" && open) { open = 0; solved = now; needed = count; times++ }
			print this, open + 0, (hints == "" ? 0 : hints), started + 0, solved + 0, needed + 0, times + 0
		}' .progress >.progress.new
	mv .progress.new .progress
}
checked() { # checked [answer]: is the case solved?
	missing=0 answer=${1:-}
	. "./$dir/check.sh"
	[ $missing = 0 ]
}

case ${1:-} in case | hint | show | check | build | stop | remove | test) lock ;; esac
case ${1:-} in
case)
	echo "Setting up. The first time takes a minute."
	begin "${2:-1}"
	now
	note started
	printf '\n%s\n\n%s\n\n%s\n\nStuck? Open a second window on your computer. For a hint about task 2, type:\n     %s hint 2\nOr to see what to type for it:\n     %s show 2\n' "$(sed -n 's/^# //p' "$dir/case.md" | head -1)" "$(part Complaint)" "$(part 'Your job')" "$me" "$me"
	;;
shell)
	name=${2:-$(first)}
	where=$(box "$name")
	exec docker exec -it "$where" sh -l
	;;
screen) # where the screen of Windows is, for the part above that opens it
	[ "$(entrance)" = screen ] || { echo "This lab has no Windows." >&2; exit 1; }
	[ -n "${LAB_PLACE:-}" ] || { echo "Windows opens over SSH, also from this computer itself: LAB_SERVER=localhost $me screen" >&2; exit 1; }
	box "$(first)" >/dev/null
	echo "$HOME/windows-labs/screen/screen.sock"
	;;
copy) # copy <machine> <file> sends what is in it, for wireshark
	where=$(box "$2")
	docker exec "$where" cat "$3"
	;;
hint)
	now
	# The first one that wasn't shown yet, of all hints or of one task.
	line=$(part Hints | awk -v shown=",$hints," -v task="${2:-}" '
		/^[0-9]+\. / { on = !found && !index(shown, "," $0 + 0 ",") && (task == "" || $3 == task ":"); if (on) found = 1 } on')
	[ -n "$line" ] || { echo "There are no more hints${2:+ for task $2}."; exit 0; }
	hints=$([ "$hints" = 0 ] || echo "$hints,")${line%%.*}
	echo "$number $hints" >.now
	note help "$hints"
	echo "${line#*. }"
	;;
show) # what to type for one task. It counts as help, like a hint
	now
	task() { awk -v task="$1" '/^[0-9]+\. / { on = $0 + 0 == task } on'; }
	full=$(part 'Your job' all | task "${2:-}")
	[ "$full" != "$(part 'Your job' | task "${2:-}")" ] || { echo "Name a task whose command isn't there yet, such as: $me show 2"; exit 1; }
	case ,$hints, in
	*",c$2,"*) ;;
	*)
		hints=$([ "$hints" = 0 ] || echo "$hints,")c$2
		echo "$number $hints" >.now
		note help "$hints"
		;;
	esac
	echo "$full"
	;;
check)
	now
	box "$(first)" >/dev/null # says so if the lab has stopped
	used=$([ "$hints" = 0 ] && echo 0 || echo "$hints" | tr , '\n' | grep -c .)
	if checked "${2:-}"; then note solved "$used"; printf '\nSolved, %s.\n\n%s\n\nTo compare your commands with other ways to do it:\n     %s ways\n' "$([ "$used" = 0 ] && echo 'without help' || echo "with help: $used times")" "$(part Afterwards)" "$me"; else printf '\nNot solved yet. The machines are still on. To go back to one:\n     %s %s\nFor a hint:\n     %s hint\n' "$me" "$(entrance)" "$me"; exit 1; fi
	;;
where)
	echo "This lab runs on ${LAB_PLACE:-this computer}, with Docker $(docker version -f '{{.Server.Version}}')."
	if in_eve; then echo "Its machines are running in EVE-NG."
	elif box "$(first)" >/dev/null 2>&1; then echo "Its machines are running in Docker."
	else echo "Its machines aren't running."; fi
	;;
build) build && echo "The images are ready." ;;
stop)
	if in_eve; then
		echo "The machines run in EVE-NG. Stop them there: More actions, Stop all nodes." >&2
		exit 1
	fi
	stop
	rm -f .now .answer
	echo "Stopped. Nothing is left running."
	;;
remove)
	if in_eve -a; then
		echo "The lab in EVE-NG still needs these images. Delete the lab there first." >&2
		exit 1
	fi
	stop
	rm -f .now .answer
	old=$(docker images -q --filter "label=$mark" | sort -u)
	[ -z "$old" ] || docker rmi -f $old >/dev/null
	old=$(docker volume ls -q --filter "label=$mark")
	[ -z "$old" ] || docker volume rm $old >/dev/null
	echo "Removed the lab's machines, networks and images."
	;;
test) # every case must fail its check before the repair, and after a shortcut that repairs
	# nothing (shortcut.sh, if there is one), and pass it after the repair. test 2 plays only case 2
	wrong_cases=0
	for file in cases/${2:-*}[!0-9]*/case.md; do
		begin "$(number "$file")"
		now
		echo "case $(number "$file"), broken:"
		if checked; then echo "  WRONG: it already counts as solved"; wrong_cases=1; fi
		if [ -f "$dir/shortcut.sh" ]; then
			. "./$dir/shortcut.sh"
			now
			echo "case $(number "$file"), with a shortcut:"
			if checked "$answer"; then echo "  WRONG: the shortcut counts as solved"; wrong_cases=1; fi
			begin "$(number "$file")"
			now
		fi
		. "./$dir/solve.sh"
		echo "case $(number "$file"), repaired:"
		checked "$answer" || { echo "  WRONG: the repair doesn't count"; wrong_cases=1; }
	done
	stop
	rm -f .now .answer
	[ $wrong_cases = 0 ] && echo "Every case fails before the repair and passes after it."
	exit $wrong_cases
	;;
*) help ;;
esac
