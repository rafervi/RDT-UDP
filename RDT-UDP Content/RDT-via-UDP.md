# Network and Internet Technologies WiSe 2026/27<br/>- Transport Layer - UDP and Reliable Data Transfer<br/>- Project Work 3.1

## Prerequisites/Resources

For the practical project, you need

- your own computer, with
  - Wireshark installed (may be useful)
- ability to record and analyze network captures with Wireshark (may be useful)
- Python dev environment on your computer
  - your IDE properly setup
  - Python3 installed
- understanding of **networking foundations** - discussed in Weeks 1–2 (Oct 15 and 22, 2026)
  - in particular on network layers, their relationships, packets, ....
- understanding of **Sockets** and **Socket Programming** discussed in Week 5 (Nov 12, 2026)
- understanding of **UDP** and the basics of **Reliable Data Transfer** discussed in Weeks 6–7 (Dec 3 and 10, 2026), in particular
  - the expectations on a reliable communication channel from the application layers point of view
  - UDP headers and multiplexing/demultiplexing
  - in how far UDP does not provide a reliable data transfer
  - approaches for improving reliability of data transfer and their possible shortcomings

## Skills to Demonstrate with this Project

With your project, you shall demonstrate the **understanding of the underlying concepts** and your **ability to practically perform the following skills**:

- create Python client and server programs to demonstrate **TCP/UDP socket layer** communication
- understand the **differences in the service quality provided by TCP and UDP**
- understand approaches to **"reliable data transfer"**
- come up with and implement approaches to deal with with network issues in Python using UDP socket programming
  - **loss**
  - **delay** (which may lead to incorrect order of packets)
  - **corruption**

## Task Description

For your project, you will be provided with a Python setup consisting of
- a UDP client
- a UDP server
- a UDP proxy

The proxy is placed between the connection of client and server, and it is in charge of simulating loss/delay/corruption.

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

Currently, the server does not do serious checks on the packets it has received. And the client just does not care (well, it is UDP).

Your task is to
- get experience with running client, proxy and server in different impairment settings
- understand the existing client and server program
- come up with approaches within the server to deal with
  - packet loss
  - packet corruption
  - incorrect order of packets
- implement these approaches inside the server and the client
- demonstrate that your modified versions can successfully deal with network impairments created by the proxy

Note that the lectures provide you with ideas realized within TCP, but you are welcome to come up with your own, fresh approach.

### A Note on Timeouts

Any approach that retransmits a lost packet needs a timer. A plain `recvfrom()` blocks forever when the reply it is waiting for was dropped by the proxy, so on its own the sender never gets the chance to react.

In Python you get the timer from `socket.settimeout(seconds)`: the socket then raises `socket.timeout` instead of blocking indefinitely, and you retransmit in the `except` branch. (In Python 3.10 and later, `socket.timeout` is an alias of the built-in `TimeoutError`; both spellings work.) The provided `udp_client.py` already does this — `sock.settimeout(1.0)` in line 14 and `except socket.timeout:` in line 70. Start by reading those two lines and what happens around them.

Socket timeouts are **not covered in the lecture**. If you want the background, slides 113-116 of chapter 2 ("Socket Programming: Waiting for Multiple Events", "How Python socket.settimeout() Works?", "Python Try-Except Block", "Socket Programming: Socket Timeouts") are marked as in-depth material and deal with exactly this.

## Recommended Setting for Project Work

- build teams of approx 3 students (recommended)

## Presentation

- **approx 7 mins** - in any case **&lt;&lt; 10 mins**
- explain underlying ideas for providing reliable data transfer
- demonstrate them in practice


