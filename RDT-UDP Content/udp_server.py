#!/usr/bin/env python3
"""
Simple UDP Echo Server for testing the proxy
"""

import argparse
import socket
import time


def run_server(port):
    """Run a simple UDP echo server"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", port))

    print(f"[SERVER] UDP Echo Server listening on port {port}")
    print("[SERVER] Will echo back all received messages with timestamp")

    message_count = 0

    # [C2/C3] Receiver state
    expected_seq = 1  # next sequence number to deliver to the "application"
    buffer = {}  # [C3] early messages waiting for the gap to be filled: seq -> text
    replies = {}  # [C2] reply already sent for each seq (re-sent on duplicates)

    try:
        while True:
            data, addr = sock.recvfrom(65535)
            message_count += 1

            client_ip, client_port = addr
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

            print(
                f"\n[SERVER] [{message_count}] Received from {client_ip}:{client_port}"
            )
            print(f"[SERVER] Data: {data.decode('utf-8', errors='replace')}")

            # [C1] Read the sequence number from the packet header ("seq|payload")
            header, separator, text = data.decode("utf-8", errors="replace").partition(
                "|"
            )
            if not (separator and header.isdigit()):
                print("[SERVER] No valid sequence number in packet, ignored")
                continue
            seq = int(header)

            # [C2] Duplicate: this seq was already received (delivered or waiting
            # in the buffer). Do not process it again, re-send the stored reply.
            if seq < expected_seq or seq in buffer:
                print(f"[SERVER] = Duplicate #{seq}, not processed again")
                reply = replies.get(seq)
                if reply is not None:
                    sock.sendto(reply, addr)
                    print(f"[SERVER] Re-sent stored response to {client_ip}:{client_port}")
                continue

            # [C3] Early packet: there is a gap before it, keep it in the buffer
            if seq > expected_seq:
                print(f"[SERVER] ~ Out of order #{seq} (expected #{expected_seq}), buffered")
            buffer[seq] = text

            # Create response (numbered by the sequence number, not by arrival order)
            response = f"[ECHO #{seq} at {timestamp}] {text}"
            reply = f"{seq}|{response}".encode("utf-8")  # [C1] header for the client
            replies[seq] = reply  # [C2] remember it for duplicates

            # Send response back
            sock.sendto(reply, addr)
            print(f"[SERVER] Sent response to {client_ip}:{client_port}")

            # [C3] Deliver to the "application" strictly in order: 1, 2, 3, ...
            while expected_seq in buffer:
                print(f"[SERVER] DELIVERED in order #{expected_seq}: {buffer.pop(expected_seq)}")
                expected_seq += 1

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
