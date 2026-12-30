# Security+ chapters: what a lab can teach

Chapters of the "Security Pro 8.0" kit, exam SY0-701. A lab covers the part you do
with your hands; the kit's practice questions cover the rest.

| Chapter | A lab can teach | Form |
| --- | --- | --- |
| 1 Security concepts | Nothing on a machine | No lab: sort controls with chapter-competency-loop |
| 2 Attacks, social engineering, malware | Read a mail's hidden lines; find a hidden program and what starts it; match file hashes, quarantine | Docker |
| 3 Cryptography | Read traffic, check hashes and signatures, replace and revoke certificates | Docker |
| 4 Identity and access | End a leaver's account; groups and file rights; sudo; SSH keys instead of passwords; two different proofs | Docker |
| 5 Network architecture | Order of firewall rules, screened subnet, protecting the firewall itself. No VPN: too much equipment. 802.1X is under chapter 8 | Docker, with a map for EVE-NG as an extra |
| 6 Monitoring and network attacks | Password spraying in a log; ARP poisoning in recorded traffic; beaconing in flow lists; tune one Suricata rule | Docker |
| 7 Vulnerabilities, scanning | Find an unknown port, rank findings by a rule, repair and scan again | Docker |
| 8 Hosts, web applications | Remove what isn't needed; a readable password file; SQL injection; one customer who sees another's order. In a second lab, Wi-Fi without a radio: hostapd's settings file and `eapol_test` stand for the access point, and the logins to FreeRADIUS are real. One password for all or an account each; a new access point that the server doesn't know; an evil twin and a missing certificate check | Docker |
| 9 Incidents, logs, forensics, backup | A timeline across time zones; save evidence before it disappears; choose a good backup | Docker |
| 10 Cloud, email | SPF and DMARC; a new DKIM key; a too-open storage rule. No virtualisation or mobile | Docker |
| 11 Change, automation | Undo one change with Git; a script that checks a baseline; a script that can run twice; the allow list after an update | Docker |

Look in the course's `<course>-labs` folder before you build one again.

## Chapters after 11

Wait until the kit marks them ready. They are mostly about rules, contracts and
risk, so ask first if there is anything to do on a machine.

## Exam versions

The topic numbers in `objectives:` lines belong to the version in the kit's
`hub.json`. `security-plus-new-exam.md` has the next version. When the kit moves to
another version, check all those lines again.
