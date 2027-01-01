# Practise subnets

An IPv4 address has 32 **bits**, each a zero or a one: eight for each of the four numbers. The **prefix**, such as /26, says how many bits at the start name the network. The others number the devices. The **mask** has a one for each network bit. Eight ones make 255.

## Which network is it in?

Take 10.0.0.70/26.

1. The mask is 255.255.255.192. Look at the number that isn't 255 or 0. Here it's the fourth, 192.
2. Take 256 minus that number. 256 - 192 = 64. That's the **step**.
3. Count in steps from zero: 0, 64, 128, 192. The last start that isn't more than 70 is 64. The **network address** is 10.0.0.64.
4. The next network starts at 10.0.0.128. One less is the **broadcast address**, 10.0.0.127. One less again is the last address for a device, 10.0.0.126.

| Prefix | Ends in | Step | Devices |
| --- | --- | --- | --- |
| /25 | 128 | 128 | 126 |
| /26 | 192 | 64 | 62 |
| /27 | 224 | 32 | 30 |
| /28 | 240 | 16 | 14 |
| /29 | 248 | 8 | 6 |
| /30 | 252 | 4 | 2 |

## The harder ones

From /17 to /23 the step is in the third number, and everything else is the same. Add 8 to the prefix, and use the table: /20 has the mask number and the step of /28. The fourth number is 0 at the start of a network and 255 at its end.

## How big must it be?

Add 2 to the number of devices, for the network address and the broadcast address. Then double from 1 until it fits: 2, 4, 8, 16, 32. That's five times, so five bits, and 32 - 5 = /27.

## IPv6 rooms

With /60, the last digit of the fourth group is yours. Count 0 to 9 and then a, b, c, d, e, f. Room 0 comes first, so room 10 has an a.
