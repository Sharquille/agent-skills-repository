#!/usr/bin/env python3
"""Calculates the answers of the page's subnet questions again, with Python's own ipaddress. Needs node."""
import json, re, shutil, subprocess, unittest
from ipaddress import ip_address, ip_network
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "assets/page/page/subnets.js"
ROUNDS = """const s = require(process.argv[1]), all = [];
for (const level of ["easy", "hard"]) for (let n = 0; n < 1000; n++) all.push([level, s.round(level).map((q) => ({ ...q, accepted: s.right(q, q.answer) }))]);
console.log(JSON.stringify(all));"""
RIGHT = "const s = require(process.argv[1]); console.log(JSON.stringify(JSON.parse(process.argv[2]).map(([kind, answer, typed]) => s.right({ kind, answer }, typed))));"


def node(code, *words):
    return json.loads(subprocess.run(["node", "-e", code, str(FILE), *words], capture_output=True, text=True, check=True).stdout)


def solve(kind, ask):
    pairs = re.findall(r"(\d+\.\d+\.\d+\.\d+/\d+)", ask)
    nets = [ip_network(pair, strict=False) for pair in pairs]
    prefix = int(re.search(r"/(\d+)", ask)[1]) if kind in ("mask", "fit") else 0
    if kind in ("network", "broadcast", "last"):
        return str(nets[0][{"network": 0, "broadcast": -1, "last": -2}[kind]])
    if kind == "mask":
        return str(ip_network(f"0.0.0.0/{prefix}").netmask)
    if kind == "fit":
        return str(ip_network(f"0.0.0.0/{prefix}").num_addresses - 2)
    if kind == "size":
        devices = int(re.search(r"for (\d+) devices", ask)[1])
        return "/" + str(max(p for p in range(1, 31) if 2 ** (32 - p) - 2 >= devices))
    if kind == "same":
        return "yes" if nets[0] == nets[1] else "no"
    block, room = re.search(r"(2001:\S+/60).* room (\d+)\?", ask).groups()
    return format(int(list(ip_network(block).subnets(new_prefix=64))[int(room)].network_address.exploded.split(":")[3], 16), "x")


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class Subnets(unittest.TestCase):
    def test_every_answer_is_right(self):
        for level, questions in node(ROUNDS):
            self.assertEqual(len({q["kind"] for q in questions}), 6)
            small = 0
            for q in questions:
                self.assertEqual(q["answer"], solve(q["kind"], q["ask"]), q["ask"])
                self.assertTrue(q["accepted"], q["ask"])
                self.assertIn(q["answer"].lstrip("/"), q["how"][-1])
                for address, prefix in re.findall(r"(\d+\.\d+\.\d+\.\d+)/(\d+)", q["ask"]):
                    net = ip_network(f"{address}/{prefix}", strict=False)
                    self.assertTrue(ip_address(address).is_private and ip_address(address) not in (net[0], net[-1]), q["ask"])
                if q["kind"] not in ("size", "room"):
                    small += int(re.search(r"/(\d+)", q["ask"])[1]) < 24
            self.assertGreaterEqual(small, 3 if level == "hard" else 0)

    def test_is_fair_and_strict(self):
        fair = [["size", "/26", "26"], ["size", "/26", " /26 "], ["room", "2a", "002A"], ["same", "yes", "Y"], ["fit", "1022", "1,022"], ["network", "10.0.0.0", " 10.0.0.0 "]]
        wrong = [["size", "/26", "27"], ["size", "/26", ""], ["same", "yes", "no"], ["network", "10.0.0.0", "10.0.0.256"], ["network", "10.0.0.0", "10.0.0"], ["room", "2a", "2b"]]
        self.assertEqual(node(RIGHT, json.dumps(fair + wrong)), [True] * len(fair) + [False] * len(wrong))


if __name__ == "__main__":
    unittest.main()
