# tshark and PyShark automation

Use this reference for repeatable tshark batch output and Python-based live or offline packet processing. The parent skill and `api-reference.md` contain the shared protocol hierarchy, conversation, endpoint, and field-extraction commands.

## Analysis sequence

1. **Extract Protocol Statistics** — Generate protocol hierarchy and conversation statistics from the capture
2. **Identify Top Talkers** — Rank source/destination IPs by volume and connection count
3. **Detect Suspicious Flows** — Flag port scanning patterns, unusual port usage, and high-frequency connections
4. **Extract Network IOCs** — Pull unique IPs, domains from DNS queries, and URLs from HTTP traffic
5. **Analyze DNS Traffic** — Detect DNS tunneling via high-entropy subdomain queries and excessive TXT records
6. **Generate Analysis Report** — Produce structured report with flow summaries and threat indicators

## tshark additions for automation

Extract DNS names and record types for IOC and anomaly processing:

```bash
# DNS query extraction
tshark -r capture.pcap -Y "dns.qry.name" -T fields -e dns.qry.name -e dns.qry.type
```

Bound live automation by packet count when a rolling or timed capture is unnecessary:

```bash
# Read live capture
tshark -i eth0 -c 1000 -w output.pcap
```

Emit JSON for downstream scripts:

```bash
# JSON output
tshark -r capture.pcap -T json > output.json
```

## PyShark Python API

```python
import pyshark

# Read PCAP file
cap = pyshark.FileCapture("capture.pcap")
for pkt in cap:
    print(pkt.ip.src, pkt.ip.dst)

# Live capture with display filter
cap = pyshark.LiveCapture(interface="eth0", display_filter="http")
cap.sniff(timeout=30)

# Access packet layers
for pkt in cap:
    if hasattr(pkt, "dns"):
        print(pkt.dns.qry_name)
    if hasattr(pkt, "http"):
        print(pkt.http.host, pkt.http.request_uri)

# BPF capture filter
cap = pyshark.LiveCapture(interface="eth0", bpf_filter="port 53")
```

Use `FileCapture` for repeatable offline runs and `LiveCapture` only on authorized interfaces. Aggregate the emitted IP, DNS, HTTP, timestamp, port, and length fields to calculate protocol distributions and top talkers. Flag SYN fan-out, unusual destination ports, repeated connections at regular intervals, large outbound flows, high-entropy subdomains, and excessive TXT queries for analyst review.

## Destination extraction from encrypted and HTTP traffic

Identify what a host actually contacted, including over TLS where the payload
is opaque:

```bash
# TLS SNI — server names requested inside the ClientHello
tshark -r capture.pcap -Y "tls.handshake.type == 1" -T fields -e tls.handshake.extensions_server_name

# HTTP virtual hosts and requested paths
tshark -r capture.pcap -Y "http.request" -T fields -e http.host -e http.request.uri
```

SNI is sent in cleartext during the handshake, so it resolves destinations that
a payload-only view would miss. Correlate the SNI list against the DNS query
list: a TLS session whose SNI never appears in a preceding DNS response
suggests hardcoded addresses or DNS performed over a separate channel.

## Expected output

- JSON report with protocol statistics and top talkers
- Suspicious flow detections with severity ratings
- Extracted IOCs (IPs, domains, URLs)
- DNS anomaly analysis results
