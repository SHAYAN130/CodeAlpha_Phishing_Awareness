"""
Educational packet metadata sniffer for explicitly authorized lab networks.

This tool records packet headers only. It does not print or save packet payloads.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

try:
    from scapy.all import ICMP, IP, TCP, UDP, sniff
except ImportError as exc:
    print("ERROR: Scapy is required. Install it with: python -m pip install scapy")
    print("Windows may also require Npcap in WinPcap-compatible mode.")
    raise SystemExit(2) from exc


def protocol_name(packet) -> str:
    if TCP in packet:
        return "TCP"
    if UDP in packet:
        return "UDP"
    if ICMP in packet:
        return "ICMP"
    return "Other IP"


def analyze_packet(packet, writer, csv_file, protocol_counts, state) -> None:
    if IP not in packet:
        return

    state["captured"] += 1
    ip = packet[IP]
    protocol = protocol_name(packet)
    protocol_counts[protocol] += 1

    source_port = packet[TCP].sport if TCP in packet else packet[UDP].sport if UDP in packet else ""
    destination_port = packet[TCP].dport if TCP in packet else packet[UDP].dport if UDP in packet else ""
    captured_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    writer.writerow([
        state["captured"],
        captured_at,
        ip.src,
        ip.dst,
        source_port,
        destination_port,
        protocol,
        len(packet),
    ])
    csv_file.flush()

    print(
        f"[{state['captured']:03d}] {captured_at} "
        f"{ip.src}:{source_port or '-'} -> {ip.dst}:{destination_port or '-'} "
        f"{protocol} {len(packet)} bytes"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture limited packet metadata on an authorized network.")
    parser.add_argument("--count", type=int, default=20, help="Maximum packets to capture (1-1000)")
    parser.add_argument("--interface", default=None, help="Optional network interface name")
    parser.add_argument("--filter", default="ip", help="BPF capture filter")
    parser.add_argument("--output", default="packet_logs.csv", help="CSV metadata output path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not 1 <= args.count <= 1000:
        print("ERROR: --count must be between 1 and 1000.")
        return 2
    if os.name == "nt" and not os.environ.get("NPF"):
        print("NOTE: On Windows, install Npcap and run this script from an authorized elevated terminal.")

    output = Path(args.output).resolve()
    print("================================")
    print("     CODEALPHA NETWORK SNIFFER")
    print("================================")
    print("AUTHORIZED NETWORK MONITORING ONLY.")
    print("Packet payloads are not collected or printed.")
    print(f"Maximum packets: {args.count}")

    protocol_counts: Counter[str] = Counter()
    state = {"captured": 0}

    try:
        with output.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow([
                "Packet Number",
                "Capture Time",
                "Source IP",
                "Destination IP",
                "Source Port",
                "Destination Port",
                "Protocol",
                "Packet Size",
            ])
            try:
                sniff(
                    iface=args.interface,
                    filter=args.filter,
                    prn=lambda packet: analyze_packet(packet, writer, csv_file, protocol_counts, state),
                    store=False,
                    count=args.count,
                )
            except PermissionError as exc:
                print(f"\nERROR: Capture permission denied: {exc}")
                print("Windows: install Npcap and use an Administrator terminal.")
                print("Linux/macOS: use sudo or grant a suitable capture capability.")
                return 3
            except OSError as exc:
                print(f"\nERROR: Packet capture could not start: {exc}")
                print("Check the interface name and local capture permissions.")
                return 4
    except KeyboardInterrupt:
        print("\nCapture stopped by user.")

    print("\n========== SUMMARY ==========")
    print("Total packets captured:", state["captured"])
    for protocol, total in sorted(protocol_counts.items()):
        print(f"{protocol}: {total}")
    print("Packet metadata saved in:", output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
