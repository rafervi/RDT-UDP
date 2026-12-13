#!/usr/bin/env python3
"""
Simple UDP Echo Server for testing the proxy
"""

import argparse
import socket
import time

from rdt_packet import ACK, DATA, SKIP, make_packet, parse_packet


def run_server(port):
    """Run a simple UDP echo server"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", port))

    print(f"[SERVER] UDP Echo Server listening on port {port}")
    print("[SERVER] Will echo back all received messages with timestamp")

    message_count = 0
    corrupted_count = 0

    # [C2/C3] Receiver state
    expected_seq = 1  # next sequence number to deliver to the "application"
    buffer = {}  # [C3] messages waiting for a gap to be filled: seq -> text (None = skipped)
    replies = {}  # [C2] reply already sent for each seq (re-sent on duplicates)

    try:
        while True:
            data, addr = sock.recvfrom(65535)
            client_ip, client_port = addr

            # [A2] Verify checksum: damaged packets are dropped without a reply
            parsed = parse_packet(data)
            if parsed is None or parsed[0] not in (DATA, SKIP):
                corrupted_count += 1
                print(f"\n[SERVER] CORRUPTED packet dropped (total: {corrupted_count})")
                continue

            ptype, seq, payload = parsed

            # The client gave up on this seq: stop waiting for it
            if ptype == SKIP:
                if seq >= expected_seq and seq not in buffer:
                    buffer[seq] = None  # placeholder, so the gap can be closed
                    print(
                        f"\n[SERVER] SKIP #{seq}: client gave up, gap will be skipped"
                    )
                else:
                    print(f"\n[SERVER] SKIP #{seq}: already received, nothing to skip")
                # Always confirm, even if the skip itself is a duplicate
                sock.sendto(make_packet(SKIP, seq), addr)
            else:
                text = payload.decode("utf-8")
                message_count += 1
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

                print(
                    f"\n[SERVER] [{message_count}] Received #{seq} from {client_ip}:{client_port}"
                )
                print(f"[SERVER] Data: {text}")

                # [C2] Duplicate: this seq was already received (delivered or waiting
                # in the buffer). Do not process it again, re-send the stored reply.
                if seq < expected_seq or seq in buffer:
                    print(f"[SERVER] = Duplicate #{seq}, not processed again")
                    reply = replies.get(seq)
                    if reply is not None:
                        sock.sendto(reply, addr)
                        print(
                            f"[SERVER] Re-sent stored response to {client_ip}:{client_port}"
                        )
                    continue

                # [C3] Early packet: there is a gap before it, keep it in the buffer
                if seq > expected_seq:
                    print(
                        f"[SERVER] ~ Out of order #{seq} (expected #{expected_seq}), buffered"
                    )
                buffer[seq] = text

                # Reply right away (ACK on arrival, not on delivery), numbered by seq
                response = f"[ECHO #{seq} at {timestamp}] {text}"
                reply = make_packet(ACK, seq, response.encode("utf-8"))
                replies[seq] = reply  # [C2] remember it for duplicates
                sock.sendto(reply, addr)
                print(f"[SERVER] Sent response to {client_ip}:{client_port}")

            # [C3] Deliver to the "application" strictly in order: 1, 2, 3, ...
            while expected_seq in buffer:
                text = buffer.pop(expected_seq)
                if text is None:
                    print(f"[SERVER] SKIPPED #{expected_seq} (never arrived)")
                else:
                    print(f"[SERVER] DELIVERED in order #{expected_seq}: {text}")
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
