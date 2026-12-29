# Every line, and the title of the window, says which machine you are on.
PS1='\[\e]0;\h\a\]\h:\w\$ '

# man <program> opens its manual. The small programs of BusyBox have none, so it shows their short help.
man() {
	if ! command man -w "$@" >/dev/null 2>&1 && busybox --list | grep -qxF -- "$1"; then
		echo "$1 has no long manual here. This is its short help:"
		busybox "$1" --help 2>&1
	else
		command man "$@"
	fi
}
