#!/usr/bin/env python3
"""
Simple UDP Echo Server for testing the proxy
"""

import argparse
import socket
import time

from rdt_packet import ACK, DATA, make_packet, parse_packet


def run_server(port):
    """Run a simple UDP echo server"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", port))

    print(f"[SERVER] UDP Echo Server listening on port {port}")
    print("[SERVER] Will echo back all received messages with timestamp")

    message_count = 0
    corrupted_count = 0

    try:
        while True:
            data, addr = sock.recvfrom(65535)
            client_ip, client_port = addr

            # Verify checksum: damaged packets are dropped without a reply
            parsed = parse_packet(data)
            if parsed is None or parsed[0] != DATA:
                corrupted_count += 1
                print(f"\n[SERVER] CORRUPTED packet dropped (total: {corrupted_count})")
                continue

            _, seq, payload = parsed
            text = payload.decode("utf-8")
            message_count += 1
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

            print(
                f"\n[SERVER] [{message_count}] Received from {client_ip}:{client_port}"
            )
            print(f"[SERVER] Data: {text}")

            # Create response
            response = f"[ECHO #{message_count} at {timestamp}] {text}"

            # Send response back with the same sequence number
            sock.sendto(make_packet(ACK, seq, response.encode("utf-8")), addr)
            print(f"[SERVER] Sent response to {client_ip}:{client_port}")

    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down...")
    finally:
        sock.close()


def main():
    parser = argparse.ArgumentParser(description="Simple UDP Echo Server")
    parser.add_argument(
        "--port", type=int, default=9999, help="Port to listen on (default: 9999)"
    )

    args = parser.parse_args()
    run_server(args.port)


if __name__ == "__main__":
    main()
