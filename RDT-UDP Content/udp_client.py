#!/usr/bin/env python3
"""
Simple UDP Client for testing the proxy
"""

import argparse
import socket
import threading
import time

from rdt_packet import ACK, DATA, SKIP, make_packet, parse_packet


def run_client(server_ip, server_port, num_messages, interval, timeout, max_retries):
    """Run a simple UDP client that sends and receives messages asynchronously"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(0.2)  # Short timeout for non-blocking receive

    print(f"[CLIENT] Connecting to {server_ip}:{server_port}")
    print(f"[CLIENT] Will send {num_messages} messages with {interval}s interval")
    print(f"[CLIENT] Retransmission timeout {timeout}s, max {max_retries} retries")
    print("-" * 60)

    # Shared state with locks
    sent_count = 0
    received_count = 0
    corrupted_count = 0
    gave_up_count = 0
    retransmit_count = 0
    TIMEOUT = timeout
    MAX_RETRIES = max_retries
    SKIP_RETRIES = 30  # a SKIP is small and important: retry it longer
    send_times = {}  # Track send time for each message number
    waiting = {}  # seq -> message still waiting for its reply
    skips = {}  # seq -> SKIP notice still waiting for the server's confirmation
    stats_lock = threading.Lock()
    running = threading.Event()
    running.set()

    start_time = time.time()

    def receive_handler():
        """Handle receiving responses in separate thread"""
        nonlocal received_count, corrupted_count, gave_up_count, retransmit_count

        while running.is_set():
            try:
                data, addr = sock.recvfrom(65535)
                receive_time = time.time()
                parsed = parse_packet(data)  # None if the checksum does not match

                with stats_lock:
                    if parsed is None or parsed[0] not in (ACK, SKIP):
                        # Treated like a lost reply: the timeout retransmits
                        corrupted_count += 1
                        print("[CLIENT] ⚠ Received CORRUPTED response, dropped")
                    elif parsed[0] == SKIP:
                        # The server confirmed that it will skip this seq
                        _, seq, _ = parsed
                        if skips.pop(seq, None) is not None:
                            print(f"[CLIENT] Server confirmed skip of #{seq}")
                    else:
                        _, seq, payload = parsed
                        if seq in waiting:
                            rtt = (receive_time - send_times[seq]) * 1000
                            print(
                                f"[CLIENT] ✓ Received valid response (RTT: {rtt:.1f}ms)"
                            )
                            print(f"[CLIENT]   {payload.decode('utf-8')}")
                            received_count += 1
                            waiting.pop(seq)
                        else:
                            print(f"[CLIENT] duplicate reply for #{seq}, ignored")

            except socket.timeout:
                # No data available, still run the resend check below
                pass
            except Exception as e:
                if running.is_set():
                    print(f"[CLIENT] Receive error: {e}")

            now = time.time()
            with stats_lock:
                # Resend overdue messages, or give up after MAX_RETRIES
                for seq, entry in list(waiting.items()):
                    if now - entry["sent_at"] > TIMEOUT:
                        if entry["retries"] < MAX_RETRIES:
                            sock.sendto(entry["data"], (server_ip, server_port))
                            entry["sent_at"] = now
                            entry["retries"] += 1
                            retransmit_count += 1
                            print(
                                f"[CLIENT] ↻ Retransmitting #{seq} (retry {entry['retries']})"
                            )
                        else:
                            print(f"[CLIENT] ✗ Too many retries, dropping #{seq}")
                            del waiting[seq]
                            gave_up_count += 1
                            # Tell the server to stop waiting for this seq,
                            # otherwise it can never deliver the later messages
                            skip = make_packet(SKIP, seq)
                            sock.sendto(skip, (server_ip, server_port))
                            skips[seq] = {"data": skip, "sent_at": now, "retries": 0}

                # The SKIP notice can get lost too: resend it like a message
                for seq, entry in list(skips.items()):
                    if now - entry["sent_at"] > TIMEOUT:
                        if entry["retries"] < SKIP_RETRIES:
                            sock.sendto(entry["data"], (server_ip, server_port))
                            entry["sent_at"] = now
                            entry["retries"] += 1
                        else:
                            print(f"[CLIENT] ✗ Server never confirmed skip of #{seq}")
                            del skips[seq]

    # Start receive thread
    receive_thread = threading.Thread(target=receive_handler, daemon=True)
    receive_thread.start()

    # Send messages
    try:
        for i in range(1, num_messages + 1):
            message = f"Message #{i} from client at {time.strftime('%H:%M:%S')}"
            data = make_packet(DATA, i, message.encode("utf-8"))
            try:
                # Send message
                print(f"\n[CLIENT] Sending: {message}")
                send_time = time.time()
                with stats_lock:
                    sent_count += 1
                    send_times[i] = send_time
                    waiting[i] = {
                        "data": data,
                        "sent_at": send_time,
                        "retries": 0,
                    }
                sock.sendto(data, (server_ip, server_port))

                # Wait before sending next message
                if i < num_messages:
                    time.sleep(interval)

            except Exception as e:
                print(f"[CLIENT] Send error: {e}")

    except KeyboardInterrupt:
        print("\n[CLIENT] Interrupted by user")

    # Wait until every message is delivered or dropped, and every skip confirmed
    print("\n[CLIENT] Waiting for remaining responses...")
    while True:
        with stats_lock:
            remaining = len(waiting) + len(skips)
        if remaining == 0:
            break
        time.sleep(0.1)

    # Stop receive thread
    running.clear()
    receive_thread.join(timeout=1.0)

    total_time = time.time() - start_time

    # Print statistics
    print("\n" + "=" * 60)
    print("[CLIENT] STATISTICS")
    print("=" * 60)
    print(f"Total messages sent:         {sent_count}")
    print(
        f"Valid responses received:    {received_count} ({received_count / sent_count * 100:.1f}%)"
    )
    print(f"Retransmitted messages sent: {retransmit_count}")
    print(f"Corrupted replies discarded: {corrupted_count}")
    print(
        f"Dropped messages:            {gave_up_count} ({gave_up_count / sent_count * 100:.1f}%)"
    )
    print(f"Total time:                  {total_time:.2f}s")
    print("=" * 60)

    sock.close()


def main():
    parser = argparse.ArgumentParser(description="Simple UDP Client")
    parser.add_argument(
        "--server-ip",
        default="127.0.0.1",
        help="Server IP address (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--server-port",
        type=int,
        default=8888,
        help="Server port (default: 8888 - proxy port)",
    )
    parser.add_argument(
        "--num-messages",
        type=int,
        default=10,
        help="Number of messages to send (default: 10)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=1.0,
        help="Interval between messages in seconds (default: 1.0)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=1.0,
        help="Retransmission timeout in seconds; use more than 2x the proxy delay (default: 1.0)",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=10,
        help="Retries before a message is dropped (default: 10)",
    )

    args = parser.parse_args()
    run_client(
        args.server_ip,
        args.server_port,
        args.num_messages,
        args.interval,
        args.timeout,
        args.max_retries,
    )


if __name__ == "__main__":
    main()
