#!/usr/bin/env python3
"""Runs a Cisco switch or router in this machine, from the learner's own image. CISCO=router makes it a router.
A second Cisco machine in the same lab needs CISCO_NUMBER=2.

switch.py            starts it, and holds the other end of its console cable
console              is that cable, for the learner: what they type goes to it
ios "<command>" ...  runs commands on it in enable mode, and prints what it says
cable <port> out|in  pulls the network cable out of a port, such as 1 for Gi0/1, or puts it back

The lab checks with ios, through its auxiliary port, so nothing appears in the learner's window.
"""
import fcntl, hashlib, json, os, re, select, shutil, signal, socket, subprocess, sys, termios, time, tty
from pathlib import Path

CONSOLE, AUX, QEMU, CABLE, READY = "/run/console.sock", "/run/aux.sock", "/run/qemu.sock", "/run/cable.sock", Path("/ready")
IMAGE, DISK, SAVED = Path("/cisco.qcow2"), Path("/root/disk.qcow2"), Path("/saved")
KIND = os.environ.get("CISCO", "switch")
NUMBER = int(os.environ.get("CISCO_NUMBER", 1))  # two Cisco machines in one lab need different MAC addresses
PROMPT = re.compile(rb"(?:^|[\r\n])[A-Za-z][\w.-]*(?:\([\w-]+\))?([>#]) ?$")
BOOTED = b"Press RETURN to get started!"  # with a full stop it means that somebody logged out
DIALOG = b"initial configuration dialog? [yes/no]: "  # what a new router asks first
LEAVE = b"\x1d"  # Ctrl and ]


def connect(path):
    line = socket.socket(socket.AF_UNIX)
    line.connect(path)
    return line


def until(line, pattern, most):
    """Reads until the pattern is at the end and nothing follows."""
    data, end = b"", time.time() + most
    while time.time() < end:
        if select.select([line], [], [], 0.1)[0]: data += line.recv(65536)
        elif pattern.search(data): return data
    raise TimeoutError(data[-300:].decode(errors="replace"))


def say(line, command, most=30):
    line.sendall(command.encode() + b"\r")
    data = b""
    while True:
        data += until(line, re.compile(PROMPT.pattern + rb"|\[confirm\] ?$|\]\? ?$"), most)
        if PROMPT.search(data): break
        line.sendall(b"\r")  # the usual answer to a question is Enter
    return data.decode(errors="replace").replace("\r", "").partition("\n")[2].rpartition("\n")[0]


def ask(commands, end):
    """In enable mode, through the auxiliary port."""
    with open(AUX + ".lock", "w") as turn:
        fcntl.flock(turn, fcntl.LOCK_EX)
        with connect(AUX) as line:
            while True:
                line.sendall(b"\r")
                try: prompt = PROMPT.search(until(line, PROMPT, 2))
                except TimeoutError: prompt = None
                if prompt and prompt[1] == b"#": break
                if time.time() > end: raise SystemExit(f"The {KIND} doesn't answer. Start the case again.")
                if prompt: line.sendall(b"exit\r"); time.sleep(1)  # its rights count from the next login
            if b"(" in prompt[0]: say(line, "end")  # something stopped halfway
            say(line, "terminal length 0")
            return "\n".join(filter(None, (say(line, command) for command in commands)))


def ios(commands, most=70):
    """One that restarts gets time to come back."""
    end = time.time() + most
    while not READY.exists():
        if time.time() > end: raise SystemExit(f"The {KIND} doesn't answer.")
        time.sleep(0.3)
    return ask(commands, end)


def qemu(name, words=None):
    with connect(QEMU) as line:
        lines = line.makefile("rw")
        lines.readline()
        for ask in ({"execute": "qmp_capabilities"}, {"execute": name, "arguments": words or {}}):
            lines.write(json.dumps(ask) + "\n"); lines.flush()
            while "event" in (said := json.loads(lines.readline())): pass
        if "error" in said: raise SystemExit(said["error"]["desc"])
        return said["return"]


def cables():
    """The lab's networks, in the order of their addresses, because Docker's own order differs at each start."""
    said = subprocess.run(["ip", "-4", "-o", "addr"], capture_output=True, text=True).stdout
    address = {port: [int(n) for n in numbers.split(".")] for port, numbers in re.findall(r"(eth\d+)\s+inet ([\d.]+)", said)}
    ports = sorted((p.name for p in Path("/sys/class/net").glob("eth*")), key=lambda port: (address.get(port, []), port))
    Path("/run/ports").write_text(" ".join(ports))
    return ports


def start(state, ports):
    """Starts QEMU, on a new layer over the image, and connects its ports to the lab's networks."""
    DISK.unlink(missing_ok=True)
    if state: shutil.copyfile(state.with_suffix(".disk"), DISK)
    else: subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-b", IMAGE, "-F", "qcow2", DISK], check=True)
    command = ["qemu-system-x86_64", "-machine", "pc-i440fx-11.1,accel=kvm", "-cpu", "host", "-m", "768" if KIND == "switch" else "512", "-display", "none", "-nodefaults",
               "-drive", f"file={DISK},if=virtio,cache=unsafe", "-serial", f"unix:{CONSOLE},server=on,wait=off", "-serial", f"unix:{AUX},server=on,wait=off",
               "-qmp", f"unix:{QEMU},server=on,wait=off"]
    for n, port in enumerate(ports):
        command += ["-netdev", f"tap,id=n{n},ifname=tap{n},script=no,downscript=no", "-device", f"e1000,netdev=n{n},mac=50:00:00:{NUMBER:02x}:00:{n:02x}"]
    if state: command += ["-incoming", f"exec:zstd -dcq {state}"]
    child = subprocess.Popen(command)
    for n, port in enumerate(ports):
        while not Path(f"/sys/class/net/tap{n}").exists():
            if child.poll() is not None: return child
            time.sleep(0.05)
        for words in (f"addr flush dev {port}", f"link add br{n} type bridge", f"link set {port} master br{n}", f"link set tap{n} master br{n}", f"link set tap{n} up", f"link set br{n} up",
                      *(f"-6 addr flush dev {one}{n}" for one in ("br", "tap")), f"-6 addr flush dev {port}"):  # so they stay silent, and the switch learns only real machines
            subprocess.run(["ip", *words.split()], check="add" not in words)
    while child.poll() is None:  # its last socket is there when it has started
        try: connect(QEMU).close(); break
        except OSError: time.sleep(0.05)
    while state and child.poll() is None and qemu("query-status")["status"] == "inmigrate": time.sleep(0.05)
    if state and child.poll() is None: qemu("cont")
    return child


def save(state):
    """Keeps it as it is now, so the next case doesn't wait for it to start."""
    while KIND == "switch" and "FWD" not in ask(["show spanning-tree vlan 1 | begin Interface"], time.time() + 60): time.sleep(2)  # its ports don't pass anything on before that
    for old in SAVED.iterdir(): old.unlink()
    new = state.with_suffix(".new")
    qemu("stop")
    qemu("migrate", {"uri": f"exec:zstd -q -1 >{new}"})
    while (now := qemu("query-migrate").get("status")) not in ("completed", "failed", "cancelled"): time.sleep(0.1)
    if now == "completed":
        shutil.copyfile(DISK, state.with_suffix(".disk"))
        new.rename(state)
    qemu("cont")


class Cable:
    """The console has room for one. This holds it, and shares it with every window of the learner."""
    def __init__(self):
        self.switch, self.windows, self.last, self.opened = connect(CONSOLE), [], BOOTED + b"\r\n", False
        self.door = socket.socket(socket.AF_UNIX)
        Path(CABLE).unlink(missing_ok=True)
        self.door.bind(CABLE); self.door.listen()

    def show(self, data):
        if self.opened: self.last = (self.last + data)[-1500:]  # before that, a message could give the fault of the case away
        for window in self.windows[:]:
            try: window.sendall(data)
            except OSError: self.windows.remove(window)

    def turn(self, held=False):
        """Gives back what it says. Held: the learner's keys don't count."""
        said = b""
        for one in select.select([self.switch, self.door, *self.windows], [], [], 0.2)[0]:
            if one is self.switch:
                said = one.recv(65536)
                if not said: raise SystemExit(f"The {KIND} has stopped.")
            elif one is self.door:
                window = one.accept()[0]
                window.sendall(self.last)
                self.windows.append(window)
                self.opened = True
            else:
                try: keys = one.recv(4096)
                except OSError: keys = b""
                if not keys: self.windows.remove(one)
                elif not held: self.switch.sendall(keys)
        return said

    def booted(self, seen):
        """It says that it's ready some seconds too soon. So wait, and give the auxiliary port its rights if they weren't saved.
        Its website goes off too, because it prints an error about a certificate at each start. And it mustn't look for
        a computer with the name of each mistyped word: that stops the console for half a minute."""
        self.show(f"One moment. The {KIND} is almost ready.\r\n".encode())
        quiet = time.time()
        while b"%SYS-5-RESTART" not in seen or time.time() - quiet < 3:
            said = self.turn(held=True)
            if said: seen, quiet = seen + said, time.time()
        with connect(AUX) as line:
            line.sendall(b"\r")
            mode = PROMPT.search(until(line, PROMPT, 30))[1]
        if mode != b"#":
            for command in ("", "enable", "configure terminal", "no ip http server", "no ip http secure-server", "no ip domain-lookup", "line aux 0", "privilege level 15", "end", "exit"):
                self.switch.sendall(command.encode() + b"\r")
                end = time.time() + 0.6
                while time.time() < end: self.turn(held=True)
        self.show(seen.strip() + b"\r\n\r\n" + BOOTED + b"\r\n")


def run():
    about = [IMAGE.stat().st_size, int(IMAGE.stat().st_mtime), Path(__file__).read_text(), sorted(os.listdir("/sys/class/net")),
             subprocess.run(["qemu-system-x86_64", "--version"], capture_output=True, text=True).stdout, re.search("model name.*", Path("/proc/cpuinfo").read_text())[0]]
    state = SAVED / hashlib.sha256(repr(about).encode()).hexdigest()[:16]
    ports = cables()
    child = start(state, ports) if state.exists() else None
    if fresh := child is None or child.poll() is not None: child = start(None, ports)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit())
    stop, said, tail, cable = time.time() + int(os.environ.get("LAB_SECONDS", 86400)), b"", b"", Cable()
    if not fresh:
        READY.touch()
    while time.time() < stop and child.poll() is None:
        more = cable.turn()
        said, tail = said + more, (tail + more)[-len(DIALOG):]
        if tail == DIALOG:
            cable.switch.sendall(b"no\r")
            tail = b""
        if BOOTED.startswith(said.rpartition(b"\n")[2] or b"-"): continue  # the rest of this line is still to come, sometimes only after a while
        if b"%SYS-5-RELOAD" in said: READY.unlink(missing_ok=True)
        if BOOTED in said:
            READY.unlink(missing_ok=True)
            before, _, after = said.partition(BOOTED)
            cable.show(before)
            cable.booted(after)
            if fresh:
                save(state)
                fresh = False
            READY.touch()
        elif said: cable.show(said)
        said = b""


def console():
    line, old = connect(CABLE), termios.tcgetattr(0)
    print(f"\r\nThis is the console cable of the {KIND}. To unplug it, press Ctrl and ]\r", flush=True)
    tty.setraw(0)
    try:
        while True:
            for one in select.select([0, line], [], [])[0]:
                data = os.read(0, 4096) if one == 0 else line.recv(65536)
                if not data or (one == 0 and LEAVE in data): return
                if one == 0: line.sendall(data)
                else: os.write(1, data)
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, old)
        print("\r\nThe cable is unplugged.\r")


if __name__ == "__main__":
    name = Path(sys.argv[0]).name
    if name == "console": console()
    elif name == "ios": print(ios(sys.argv[1:]))
    elif name == "cable":
        port, up = sys.argv[1], sys.argv[2] == "in"
        qemu("set_link", {"name": f"n{port}", "up": up})
        subprocess.run(["ip", "link", "set", Path("/run/ports").read_text().split()[int(port)], "up" if up else "down"], check=True)  # the switch lets messages through without a link
    else: run()
