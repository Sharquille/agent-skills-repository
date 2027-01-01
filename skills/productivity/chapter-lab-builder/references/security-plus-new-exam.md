# From SY0-701 to SY0-801

What the new exam asks, and what it adds to each chapter. Compared on 27 December
2026: CompTIA's SY0-801 objectives (version 2.0) against its SY0-701 objectives,
and both against the learner's notes.

| Exam | Dates | Source |
| --- | --- | --- |
| SY0-701 | English ends 11 June 2027; other languages 13 August 2027 | [CompTIA V7](https://www.comptia.org/en-us/certifications/security/v7/) |
| SY0-801 | Started 17 November 2026 | [CompTIA V8](https://www.comptia.org/en-us/certifications/security/v8/), [objectives](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/efe4d00ab0b7980a594b83edf67db802/CompTIA_Security__SY0-801_Exam_Objectives__2.0_.pdf) |

**Which exam comes first?** Read the decision in the kit's `relevance.md`. As long
as the learner sits SY0-701, cases train SY0-701 and nothing goes into the kit.
What is new goes only into the lab's `reading.md`, marked "not on your exam".

## The new topics, in our words

The numbers for `new exam:` lines. The old number is where SY0-701 has it.

| New | Asks about | Old |
| --- | --- | --- |
| 1.1 | Security ideas and kinds of controls | 1.1, 1.2 |
| 1.2 | What a change does to security | 1.3 |
| 1.3 | Choosing cryptography | 1.4 |
| 2.1 | Describing threats and weaknesses, and scoring them | 4.3 |
| 2.2 | Who attacks, and why | 2.1 |
| 2.3 | The ways in | 2.2 |
| 2.4 | Kinds of weaknesses | 2.3 |
| 2.5 | Recognising an attack | 2.4 |
| 2.6 | Dangers of using AI | new |
| 3.1 | Cloud, on-premises and OT compared | 3.1 |
| 3.2 | Arranging the network and access to it | 3.2 |
| 3.3 | Protecting data | 3.3 |
| 3.4 | Staying up and recovering | 3.4 |
| 4.1 | Protecting systems: hardening, filters, firewalls, mail | 2.5, 4.1, 4.5 |
| 4.2 | Looking after equipment and data | 4.2 |
| 4.3 | Finding and repairing weaknesses | 4.3 |
| 4.4 | Monitoring and alerts | 4.4 |
| 4.5 | Accounts and access | 4.6 |
| 4.6 | Automation, now with AI | 4.7 |
| 4.7 | Handling an incident | 4.8 |
| 4.8 | Evidence for an investigation | 4.9 |
| 5.1 | Policies, standards, procedures | 5.1 |
| 5.2 | Risk | 5.2 |
| 5.3 | Suppliers | 5.3 |
| 5.4 | Compliance and privacy | 5.4 |
| 5.5 | Audits, tests and attack models | 5.5 |
| 5.6 | Awareness | 5.6 |

## What each chapter's reading covers

Only what the notes don't explain yet. Search the notes again before you write:
a chapter may have been revised.

| Chapter | New for the learner |
| --- | --- |
| 2 | Dangers of AI (2.6); QR codes, fake CAPTCHAs and RCS as ways in (2.3, 2.5) |
| 3 | End-to-end encrypted messages (3.2) |
| 4 | Passkeys, backup codes, just-in-time and emergency access, access reviews, gMSA (3.2, 4.5); getting around MFA (2.5) |
| 5 | Out-of-band management, Security Service Edge, device health in Zero Trust (3.2, 4.1) |
| 6 | Built-in tools used by attackers (2.3); user enumeration and altered logs (2.5, 4.8) |
| 7 | IPAM and CSPM, reading a pen test report (4.3); the life cycle of a threat (2.1) |
| 8 | Secrets in code and in public repositories (2.4, 4.1); language models inside applications (2.4, 2.6); errors that say too much (2.4) |
| 9 | Negotiation, who must be told, the post-incident report (4.7); ATT&CK, Kill Chain, Diamond Model (5.5); backups nobody can change (3.4); memory dumps, bit-level copies, log parsing (4.8) |
| 10 | BIMI (4.1); public storage and several clouds (2.4, 3.1); posture management (4.3) |
| 11 | Fail forward (1.2); desired state, guardrails, CI/CD, AI that acts by itself (4.6) |
| 12 | Choosing suppliers: RFI, RFQ, RFP and EOI, SLO, vendor registry, return on investment (5.3); audit charter, sampling, functional and behavioral testing (5.5) |
| 13 | Data steward and subprocessor, data transpose (3.3); opt-in and opt-out, training against money laundering and bribery (5.4); LMS and behavior risk scoring (5.6) |

## Gone from the list

SY0-701 names these and SY0-801 doesn't. They are still worth knowing, and still
on the learner's exam: TPM, HSM and secure enclave, steganography, blockchain,
key stretching, the parts of Zero Trust (policy engine and enforcement point),
SD-WAN and SASE by name.
