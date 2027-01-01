// Pure subnet questions for the practice page, with no access to the page itself.
var Subnets = (() => {
  "use strict";
  const KINDS = ["network", "broadcast", "last", "mask", "fit", "size", "same", "room"];
  const GIVEN_PREFIX = ["network", "broadcast", "last", "mask", "fit", "same"];
  const ORDINAL = ["first", "second", "third", "fourth"];

  function ipNumber(o) { return ((o[0] * 256 + o[1]) * 256 + o[2]) * 256 + o[3]; }
  function numberOctets(value) { return [Math.floor(value / 16777216) % 256, Math.floor(value / 65536) % 256, Math.floor(value / 256) % 256, value % 256]; }
  function ipText(o) { return o.join("."); }
  function pick(random, n) { return Math.min(n - 1, Math.max(0, Math.floor(random() * n))); }
  function between(random, lo, hi) { return lo + pick(random, hi - lo + 1); }
  function shuffle(list, random) {
    const copy = list.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = pick(random, i + 1);
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  const RANGES = [
    { start: ipNumber([10, 0, 0, 0]), end: ipNumber([10, 255, 255, 255]) },
    { start: ipNumber([172, 16, 0, 0]), end: ipNumber([172, 31, 255, 255]) },
    { start: ipNumber([192, 168, 0, 0]), end: ipNumber([192, 168, 255, 255]) }
  ];

  function block(prefix) {
    if (prefix >= 24) { const step = 2 ** (32 - prefix); return { index: 3, step, mask: [255, 255, 255, 256 - step] }; }
    if (prefix >= 16) { const step = 2 ** (24 - prefix); return { index: 2, step, mask: [255, 255, 256 - step, 0] }; }
    const step = 2 ** (16 - prefix);
    return { index: 1, step, mask: [255, 256 - step, 0, 0] };
  }

  function stepUp(o, index, step) {
    const next = o.slice();
    let at = index, add = step;
    while (at >= 0 && add > 0) {
      const total = next[at] + add;
      next[at] = total % 256;
      add = Math.floor(total / 256);
      at--;
    }
    return next;
  }

  function locate(address, prefix) {
    const b = block(prefix), start = Math.floor(address[b.index] / b.step) * b.step;
    const net = address.slice();
    net[b.index] = start;
    for (let i = b.index + 1; i < 4; i++) net[i] = 0;
    const broadcast = net.slice();
    broadcast[b.index] = start + b.step - 1;
    for (let i = b.index + 1; i < 4; i++) broadcast[i] = 255;
    const last = broadcast.slice();
    let i = 3;
    while (i >= 0 && last[i] === 0) { last[i] = 255; i--; }
    if (i >= 0) last[i]--;
    return { index: b.index, step: b.step, mask: b.mask, start, net, next: stepUp(net, b.index, b.step), broadcast, last, octets: address };
  }

  function privateNumber(random) {
    const range = RANGES[pick(random, RANGES.length)];
    return range.start + pick(random, range.end - range.start + 1);
  }

  function host(random, prefix) {
    const size = 2 ** (32 - prefix), seed = privateNumber(random), netStart = Math.floor(seed / size) * size;
    const value = netStart + 1 + pick(random, size - 2), octets = numberOctets(value);
    return { address: ipText(octets), octets, loc: locate(octets, prefix), prefix };
  }

  function stepList(step, octet) {
    const all = [];
    for (let n = 0; n < 256; n += step) all.push(n);
    if (all.length <= 8) return all.join(", ");
    const at = Math.floor(octet / step) * step, up = at + step;
    if (up > 255) return `0, ${step}, …, ${at}`;
    return at > step ? `0, ${step}, …, ${at}, ${up}` : `0, ${step}, ${2 * step}, …`;
  }

  function allSteps(step) {
    const all = [];
    for (let n = 0; n < 256; n += step) all.push(n);
    return all.length <= 8 ? all.join(", ") : `0, ${step}, ${2 * step}, …`;
  }

  function doubles(times) { return Array.from({ length: times }, (_, n) => 2 ** (n + 1)).join(", "); }

  function startHow(prefix, info) {
    const b = block(prefix), ordinal = ORDINAL[b.index], octet = info.octets[b.index];
    return [
      `The mask for /${prefix} is ${ipText(b.mask)}.`,
      `The ${ordinal} number is the one that changes. 256 - ${b.mask[b.index]} = ${b.step}, so the step is ${b.step}.`,
      `Count the ${ordinal} number in steps of ${b.step}: ${stepList(b.step, octet)}.`,
      `The ${ordinal} number, ${octet}, falls in the step that starts at ${info.start} (from ${info.start} to ${info.start + b.step - 1}).`
    ];
  }

  function netLine(prefix, info) {
    const b = block(prefix), ordinal = ORDINAL[b.index];
    const after = b.index === 3 ? "" : b.index === 2 ? " and 0 in the fourth" : " and 0 in the last two";
    return `Put ${info.start} in the ${ordinal} number${after}: the network address is ${ipText(info.net)}.`;
  }

  function broadcastLine(info) {
    return `The next start is ${ipText(info.next)}. One less than that is the broadcast address: ${ipText(info.broadcast)}.`;
  }

  function networkQuestion(random, prefix) {
    const one = host(random, prefix);
    return { kind: "network", ask: `What is the network address of ${one.address}/${prefix}?`, label: "An address, such as 10.0.0.1",
      answer: ipText(one.loc.net), how: [...startHow(prefix, one.loc), netLine(prefix, one.loc)] };
  }

  function broadcastQuestion(random, prefix) {
    const one = host(random, prefix);
    return { kind: "broadcast", ask: `What is the broadcast address of ${one.address}/${prefix}?`, label: "An address, such as 10.0.0.1",
      answer: ipText(one.loc.broadcast), how: [...startHow(prefix, one.loc), netLine(prefix, one.loc), broadcastLine(one.loc)] };
  }

  function lastQuestion(random, prefix) {
    const one = host(random, prefix);
    return { kind: "last", ask: `What is the last address a device can have in ${one.address}/${prefix}?`, label: "An address, such as 10.0.0.1",
      answer: ipText(one.loc.last), how: [...startHow(prefix, one.loc), netLine(prefix, one.loc), broadcastLine(one.loc),
        `The last address a device can have is one less than the broadcast address: ${ipText(one.loc.last)}.`] };
  }

  function maskQuestion(prefix) {
    const b = block(prefix);
    const how = b.index === 3
      ? [`A /${prefix} keeps ${prefix} bits for the network and leaves ${32 - prefix} for the devices.`,
         `Double from 1, once for each of those bits: ${doubles(32 - prefix)}. The step is ${b.step}.`,
         `256 - ${b.step} = ${b.mask[3]}, so the fourth number is ${b.mask[3]}. The first three are 255: ${ipText(b.mask)}.`]
      : [`A /${prefix} keeps ${prefix} bits for the network and leaves ${32 - prefix} for the devices.`,
         `Eight of them fill the fourth number. That leaves ${24 - prefix} in the third. Double from 1, once for each: ${doubles(24 - prefix)}. The step there is ${b.step}.`,
         `256 - ${b.step} = ${b.mask[2]}, so the third number is ${b.mask[2]}. The first two are 255 and the fourth is 0: ${ipText(b.mask)}.`];
    return { kind: "mask", ask: `What is the mask for /${prefix}?`, label: "A mask, such as 255.255.0.0", answer: ipText(b.mask), how };
  }

  function fitQuestion(prefix) {
    const total = 2 ** (32 - prefix), devices = total - 2;
    return { kind: "fit", ask: `How many devices fit in a /${prefix} network?`, label: "A number, such as 100", answer: String(devices),
      how: [`A /${prefix} leaves 32 - ${prefix} = ${32 - prefix} bits for the devices.`,
        `Double from 1, once for each bit: ${doubles(32 - prefix)}. So there are ${total} addresses.`,
        `The network address and the broadcast address are not for devices, so ${total} - 2 = ${devices} devices fit.`] };
  }

  function sizeQuestion(random, prefix) {
    const usable = (p) => 2 ** (32 - p) - 2;
    const devices = between(random, usable(prefix + 1) + 1, usable(prefix)), total = 2 ** (32 - prefix), bits = 32 - prefix, needed = devices + 2;
    return { kind: "size", ask: `What is the smallest network for ${devices} devices? The ${devices} already counts the router's port.`,
      label: "A prefix, such as /26 or 26", answer: `/${prefix}`,
      how: [`The ${devices} already includes the router's port. Add the network address and the broadcast address: ${devices} + 2 = ${needed}.`,
        `Double from 1 until it fits: ${doubles(bits)}.`,
        `That's ${bits} times, so ${bits} bits for the devices. 32 - ${bits} = ${prefix}: the smallest network is /${prefix}.`] };
  }

  function usableOffset(random, size) { return 1 + pick(random, size - 2); }

  function sameQuestion(random, prefix) {
    const size = 2 ** (32 - prefix), range = RANGES[pick(random, RANGES.length)];
    const seed = range.start + pick(random, range.end - range.start + 1), start = Math.floor(seed / size) * size;
    let first, second;
    if (random() < 0.5) { // yes: both in one block, but not the same address
      const one = usableOffset(random, size);
      let two = usableOffset(random, size);
      if (two === one) two = one === 1 ? 2 : 1;
      first = start + one; second = start + two;
    } else { // no: two addresses in neighbouring blocks, so they are close
      const canDown = start - size >= range.start, canUp = start + 2 * size <= range.end + 1;
      const other = canDown && (!canUp || random() < 0.5) ? start - size : start + size;
      first = start + usableOffset(random, size); second = other + usableOffset(random, size);
    }
    const a = numberOctets(Math.min(first, second)), b = numberOctets(Math.max(first, second));
    const one = locate(a, prefix), two = locate(b, prefix), ordinal = ORDINAL[one.index];
    const yes = ipText(one.net) === ipText(two.net);
    return { kind: "same", ask: `Are ${ipText(a)}/${prefix} and ${ipText(b)}/${prefix} in the same network?`, label: "yes or no", answer: yes ? "yes" : "no",
      how: [`The mask for /${prefix} is ${ipText(one.mask)}.`,
        `The ${ordinal} number is the one that changes. 256 - ${one.mask[one.index]} = ${one.step}, so the step is ${one.step}.`,
        `Count in steps of ${one.step}: ${allSteps(one.step)}.`,
        `${ipText(a)}: the ${ordinal} number, ${a[one.index]}, is in the step that starts at ${one.start}, so its network is ${ipText(one.net)}.`,
        `${ipText(b)}: the ${ordinal} number, ${b[one.index]}, is in the step that starts at ${two.start}, so its network is ${ipText(two.net)}.`,
        yes ? `Both addresses start at ${ipText(one.net)}, so the answer is yes.` : `The networks are different, ${ipText(one.net)} and ${ipText(two.net)}, so the answer is no.`] };
  }

  function roomQuestion(random, hard) {
    const hex = (n) => n.toString(16);
    const x = between(random, 1, 15), y = between(random, 1, 15), room = hard ? between(random, 10, 15) : between(random, 1, 15);
    const answer = hex(y) + hex(room);
    return { kind: "room", ask: `The office has 2001:db8:${hex(x)}:${hex(y)}0::/60, one /64 for each room, counted from zero. What is the fourth group for room ${room}?`,
      label: "The fourth group, such as 2a", answer,
      how: [`Each digit takes four bits, so /60 fixes the first 15 digits. Only the last digit of the fourth group is free.`,
        `The fourth group is ${hex(y)}0 (00${hex(y)}0 in full form). Its last digit goes from 0 to f: ${hex(y)}0, ${hex(y)}1, …, ${hex(y)}f.`,
        `Room 0 is ${hex(y)}0. After 9 come a, b, c, d, e and f, so room ${room} ends in ${hex(room)}: the fourth group is ${answer}.`] };
  }

  function round(level, random = Math.random) {
    const hard = level === "hard", kinds = shuffle(KINDS, random).slice(0, 6), force = new Set();
    if (hard) { // three questions that use a prefix must be below /24
      const choices = kinds.map((kind, at) => (GIVEN_PREFIX.includes(kind) ? at : -1)).filter((at) => at >= 0);
      for (const at of shuffle(choices, random).slice(0, 3)) force.add(at);
    }
    const prefixFor = (at) => hard ? between(random, 17, force.has(at) ? 23 : 30) : between(random, 25, 30);
    return kinds.map((kind, at) => {
      if (kind === "room") return roomQuestion(random, hard);
      const prefix = prefixFor(at);
      if (kind === "network") return networkQuestion(random, prefix);
      if (kind === "broadcast") return broadcastQuestion(random, prefix);
      if (kind === "last") return lastQuestion(random, prefix);
      if (kind === "mask") return maskQuestion(prefix);
      if (kind === "fit") return fitQuestion(prefix);
      if (kind === "size") return sizeQuestion(random, prefix);
      return sameQuestion(random, prefix);
    });
  }

  function parseIPv4(text) {
    const parts = text.split(".");
    if (parts.length !== 4) return null;
    const numbers = [];
    for (const part of parts) {
      if (!/^\d{1,3}$/.test(part)) return null;
      const value = Number(part);
      if (value > 255) return null;
      numbers.push(value);
    }
    return numbers;
  }
  function parseNumber(text) {
    const digits = text.replace(/[, ]/g, "");
    return /^\d+$/.test(digits) ? Number(digits) : null;
  }
  function parsePrefix(text) {
    const found = text.match(/^\/?(\d+)$/);
    if (!found) return null;
    const value = Number(found[1]);
    return value >= 0 && value <= 32 ? value : null;
  }
  function parseGroup(text) {
    return /^[0-9a-f]{1,4}$/.test(text) ? parseInt(text, 16) : null;
  }

  function right(question, typed) {
    const text = String(typed ?? "").trim().toLowerCase();
    if (!text) return false;
    const answer = String(question.answer ?? "").trim().toLowerCase();
    if (["network", "broadcast", "last", "mask"].includes(question.kind)) {
      const given = parseIPv4(text), wanted = parseIPv4(answer);
      return Boolean(given && wanted) && given.every((part, at) => part === wanted[at]);
    }
    if (question.kind === "fit") {
      const given = parseNumber(text), wanted = parseNumber(answer);
      return given !== null && wanted !== null && given === wanted;
    }
    if (question.kind === "size") {
      const given = parsePrefix(text), wanted = parsePrefix(answer);
      return given !== null && wanted !== null && given === wanted;
    }
    if (question.kind === "same") {
      if (answer === "yes") return text === "y" || text === "yes";
      if (answer === "no") return text === "n" || text === "no";
      return false;
    }
    if (question.kind === "room") {
      const given = parseGroup(text), wanted = parseGroup(answer);
      return given !== null && wanted !== null && given === wanted;
    }
    return false;
  }

  return { round, right };
})();
if (typeof module !== "undefined") module.exports = Subnets;
