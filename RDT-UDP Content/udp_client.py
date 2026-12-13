#!/usr/bin/env python3
"""
Simple UDP Client for testing the proxy
"""

import argparse
import socket
import threading
import time


def run_client(server_ip, server_port, num_messages, interval):
    """Run a simple UDP client that sends and receives messages asynchronously"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(0.2)  # Short timeout for non-blocking receive

    print(f"[CLIENT] Connecting to {server_ip}:{server_port}")
    print(f"[CLIENT] Will send {num_messages} messages with {interval}s interval")
    print("-" * 60)

    # Shared state with locks
    sent_count = 0
    received_count = 0
    corrupted_count = 0
    gave_up_count = 0
    retransmit_count = 0
    TIMEOUT = 1.0
    MAX_RETRIES = 10
    send_times = {}  # Track send time for each message number
    waiting = {}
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
                response = data.decode("utf-8", errors="replace")

                # [C1] Read the sequence number from the packet header ("seq|payload")
                # instead of searching the text for "Message #".
                # The RTT is then calculated per sequence number.
                rtt = None
                msg_num = None
                header, separator, payload = response.partition("|")
                if separator and header.isdigit():
                    msg_num = int(header)
                    response = payload  # from here on: only the echo text
                    with stats_lock:
                        if msg_num in send_times:
                            rtt = (receive_time - send_times[msg_num]) * 1000

                # Check if response is valid or corrupted
                with stats_lock:
                    if "ECHO" in response and msg_num:
                        rtt_str = f" (RTT: {rtt:.1f}ms)" if rtt else ""
                        if msg_num in waiting:
                            print(f"[CLIENT] ✓ Received valid response{rtt_str}")
                            print(f"[CLIENT]   {response}")
                            received_count += 1
                            waiting.pop(msg_num, None)
                        else:
                            print(f"duplicate reply for #{msg_num}, ignored")
                    else:
                        rtt_str = f" (RTT: {rtt:.1f}ms)" if rtt else ""
                        print(f"[CLIENT] ⚠ Received CORRUPTED response{rtt_str}")
                        print(f"[CLIENT]   {response}")
                        corrupted_count += 1

            except socket.timeout:
                # No data available, continue
                pass
            except Exception as e:
                if running.is_set():
                    print(f"[CLIENT] Receive error: {e}")
            now = time.time()
            with stats_lock: #To Fix (rafervi)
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
                        else: #Packet drops after many retries, how to fix
                            print(f"[CLIENT] ✗ Too many retries, dropping #{seq}")
                            del waiting[seq]
                            gave_up_count += 1

    # Start receive thread
    receive_thread = threading.Thread(target=receive_handler, daemon=True)
    receive_thread.start()

    # Send messages
    try:
        for i in range(1, num_messages + 1):
            message = f"Message #{i} from client at {time.strftime('%H:%M:%S')}"
            # [C1] Put the sequence number in front of the message: "seq|payload".
            # "data" is also what the retransmission code re-sends, so every retry
            # of this message carries the same sequence number.
            data = f"{i}|{message}".encode("utf-8")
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

    # Wait a bit for remaining responses
    print("\n[CLIENT] Waiting for remaining responses...")
    while True:
        with stats_lock:
            remaining = len(waiting)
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
    print(f"Retransmited messages sent:  {retransmit_count}")
    print(
        f"Corrupted replies discarded: {corrupted_count} ({corrupted_count / sent_count * 100:.1f}%)"
    )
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

    args = parser.parse_args()
    run_client(args.server_ip, args.server_port, args.num_messages, args.interval)


if __name__ == "__main__":
    main()
