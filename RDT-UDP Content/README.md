# UDP Proxy with Network Impairments

A Python-based UDP proxy system that simulates various network problems including packet loss, delay, corruption, and reordering.

## Components

1. **udp_proxy.py** - The main proxy that sits between client and server
2. **udp_server.py** - A simple UDP echo server for testing
3. **udp_client.py** - A UDP client that sends messages and tracks statistics

## Requirements

Python 3 only. No extra packages are needed: all three programs use the standard library.

On Windows, use `python` (or `py`) instead of `python3` in the commands below.

## Quick Start

### Terminal 1: Start the UDP Server

```bash
python3 udp_server.py --port 9999
```

### Terminal 2: Start the Proxy (with impairments)

```bash
# Example: 10% loss, 0-3s delay, 5% corruption
python3 udp_proxy.py --target-ip 127.0.0.1 --target-port 9999 \
  --loss 0.1 --delay 3.0 --corruption 0.05
```

### Terminal 3: Run the Client

```bash
python3 udp_client.py --server-ip 127.0.0.1 --server-port 8888 \
  --num-messages 20 --interval 0.5
```

## Detailed Usage

### UDP Proxy Options

```bash
python3 udp_proxy.py \
  --target-ip <IP>          # Required: Target server IP
  --target-port <PORT>      # Required: Target server port
  --listen-port <PORT>      # Optional: Proxy listen port (default: 8888)
  --loss <0.0-1.0>         # Optional: Packet loss probability (e.g., 0.05 = 5%)
  --delay <seconds>        # Optional: Max random delay (e.g., 5.0 = 0-5s)
  --corruption <0.0-1.0>   # Optional: Corruption probability (e.g., 0.05 = 5%)
```

### UDP Server Options

```bash
python3 udp_server.py --port <PORT>  # Default: 9999
```

### UDP Client Options

```bash
python3 udp_client.py \
  --server-ip <IP>          # Default: 127.0.0.1
  --server-port <PORT>      # Default: 8888 (proxy port)
  --num-messages <N>        # Default: 10
  --interval <seconds>      # Default: 1.0
```

## Test Scenarios

### Scenario 1: Perfect Network (Baseline)

```bash
# Terminal 1
python3 udp_server.py --port 9999

# Terminal 2
python3 udp_proxy.py --target-ip 127.0.0.1 --target-port 9999

# Terminal 3
python3 udp_client.py --num-messages 10
```

**Expected:** All messages delivered successfully with minimal delay.

### Scenario 2: High Packet Loss

```bash
# Terminal 2
python3 udp_proxy.py --target-ip 127.0.0.1 --target-port 9999 --loss 0.3

# Terminal 3
python3 udp_client.py --num-messages 20
```

**Expected:** ~30% of packets lost, client will report timeouts.

### Scenario 3: Network Delay (with potential reordering)

```bash
# Terminal 2
python3 udp_proxy.py --target-ip 127.0.0.1 --target-port 9999 --delay 5.0

# Terminal 3
python3 udp_client.py --num-messages 10 --interval 0.5
```

**Expected:** Random delays up to 5s, responses may arrive out of order.

### Scenario 4: Data Corruption

```bash
# Terminal 2
python3 udp_proxy.py --target-ip 127.0.0.1 --target-port 9999 --corruption 0.2

# Terminal 3
python3 udp_client.py --num-messages 20
```

**Expected:** ~20% of packets corrupted, client detects malformed responses.

### Scenario 5: Realistic Poor Network

```bash
# Terminal 2
python3 udp_proxy.py --target-ip 127.0.0.1 --target-port 9999 \
  --loss 0.05 --delay 2.0 --corruption 0.03

# Terminal 3
python3 udp_client.py --num-messages 30 --interval 0.3
```

**Expected:** Mix of all problems - some loss, variable delays, occasional corruption.

### Scenario 6: Extreme Conditions

```bash
# Terminal 2
python3 udp_proxy.py --target-ip 127.0.0.1 --target-port 9999 \
  --loss 0.25 --delay 8.0 --corruption 0.15

# Terminal 3
python3 udp_client.py --num-messages 50 --interval 0.2
```

**Expected:** Very unreliable network - high loss, long delays, many corruptions.

## Features

### Proxy Features

- **Packet Loss Simulation**: Randomly drops packets based on probability
- **Delay Simulation**: Adds random delay (0 to max), which naturally causes reordering
- **Corruption Simulation**: Randomly corrupts bytes in packets
- **Session Tracking**: Maintains client sessions for proper response routing
- **Multiplexing/Demultiplexing**: Correctly forwards packets and responses

### Client Features

- **Statistics Tracking**: Counts sent, received, corrupted, and lost packets
- **RTT Measurement**: Measures round-trip time for each request
- **Corruption Detection**: Identifies corrupted responses
- **Timeout Handling**: Detects lost packets via timeout

## Architecture

```
[UDP Client] ---> [UDP Proxy:8888] ---> [UDP Server:9999]
               |                    |
               | Applies:           |
               | - Loss             |
               | - Delay            |
               | - Corruption       |
               | - Reordering       |
               |                    |
[UDP Client] <--- [UDP Proxy] <------- [UDP Server:9999]
```

The proxy uses:

- One socket to listen for client packets (port 8888)
- One socket to listen for server responses (random port)
- Session tracking to route responses back to correct clients
- Threading to handle bidirectional communication

## Notes

- The proxy maintains a session table to correctly route responses back to clients
- Delay naturally causes packet reordering when different packets get different delays
- The client does not retransmit. Its socket timeout (`settimeout(1.0)`) only lets the receive thread check regularly whether to stop. After the last message it waits 2 seconds; every message without a response by then is counted as lost
- Corruption is detected by checking if the response contains expected echo patterns
- All three components can run on the same machine (localhost) or across different machines

## Troubleshooting

1. **Port already in use**: Change the ports using command-line options
2. **No responses received**: Check firewall settings (on Windows, allow Python on private networks), ensure server is running