#!/usr/bin/env python3
"""Write eve/<lab>.zip, which EVE-NG Pro can import, from a chapter lab.

  make_eve_file.py ~/development/<course>-labs/ch05-firewalls

It needs the eve-ng-topology skill next to this one. The images must be on the
EVE-NG server before the machines start: `./lab.sh build` makes them there.
"""
import json, subprocess, sys, tempfile
from pathlib import Path

from check_lab import machines

SKILLS = Path(__file__).resolve().parents[3]
TOPOLOGY = SKILLS / "engineering/eve-ng-topology/scripts"


def start_file(cables, words, hosts):
    # EVE-NG runs the lines starting with "ip " from outside the machine. It then
    # runs this whole file inside, where ip() skips them.
    lines = ["ip() { :; }"]
    for n, address in enumerate(cables.values()):
        lines += [f"ip addr add {address}/24 dev eth{n}", f"ip link set eth{n} up"]
    lines += [f"ip route add default via {w[4:]}" for w in words if w.startswith("via=")]
    lines += ["cat >>/etc/hosts <<END", *hosts, "END"]
    return "\n".join(lines) + "\n"


def main(lab):
    boxes = list(machines(lab))
    hosts = [f"{next(iter(cables.values()))} {name}" for name, _, _, cables, _ in boxes]
    names = list(dict.fromkeys(cable for box in boxes for cable in box[3]))
    middle = {cable: 260 + 360 * n for n, cable in enumerate(names)}
    networks = []
    for n, cable in enumerate(names):
        subnet = next(b[3][cable] for b in boxes if cable in b[3]).rsplit(".", 1)[0]
        networks.append({"id": n + 1, "type": "bridge", "name": f"{cable} {subnet}.0/24", "left": middle[cable], "top": 300})

    (lab / "eve").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        folder, nodes, used = Path(folder), [], {}
        for n, (name, image, memory, cables, words) in enumerate(boxes):
            (folder / f"{name}.sh").write_text(start_file(cables, words, hosts))
            if len(cables) > 1:  # between its cables, or lower down if a network is drawn there
                left = sum(middle[c] for c in cables) // len(cables)
                turn = used[left] = used.get(left, -1) + 1
                top = (600 if left in middle.values() else 290) + 150 * turn
            else:  # above and below its cable, in turn
                cable = next(iter(cables))
                turn = used[cable] = used.get(cable, -1) + 1
                left, top = middle[cable] - 60 + 150 * (turn // 2), 130 if turn % 2 == 0 else 450
            nodes.append({
                "id": n + 1, "name": name, "template": "docker", "image": f"{lab.name}-{image}:1", "console": "telnet",
                "ram": memory, "ethernet": len(cables), "icon": "Router.png" if "+router" in words else "Server.png",
                "left": left, "top": top, "config_file": f"{name}.sh",
                "ifaces": [{"name": f"eth{i}", "network": names.index(c) + 1} for i, c in enumerate(cables)],
            })
        spec, unl = folder / "spec.json", folder / f"{lab.name}.unl"
        spec.write_text(json.dumps({"lab": {"name": lab.name}, "networks": networks, "nodes": nodes}))
        unl.write_text(subprocess.run([sys.executable, TOPOLOGY / "generate_unl.py", spec], check=True, capture_output=True, text=True).stdout)
        subprocess.run([sys.executable, TOPOLOGY / "package_unl_zip.py", unl, "-o", lab / "eve" / f"{lab.name}.zip"], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]).resolve())
