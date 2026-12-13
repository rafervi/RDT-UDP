"""Packet format shared by client and server.

Header (11 bytes, network byte order): type (1) | seq (4) | length (2) | crc32 (4)
followed by the payload.
"""

import struct
import zlib

DATA = 1
ACK = 2

HEADER = struct.Struct("!BIHI")


def make_packet(ptype, seq, payload=b""):
    """Build a packet. The CRC32 covers the header (checksum field = 0) and payload."""
    empty = HEADER.pack(ptype, seq, len(payload), 0)
    crc = zlib.crc32(empty + payload)
    return HEADER.pack(ptype, seq, len(payload), crc) + payload


def parse_packet(packet):
    """Return (type, seq, payload), or None if the packet is damaged."""
    if len(packet) < HEADER.size:
        return None
    ptype, seq, length, crc = HEADER.unpack(packet[: HEADER.size])
    payload = packet[HEADER.size :]
    if length != len(payload):
        return None
    if zlib.crc32(HEADER.pack(ptype, seq, length, 0) + payload) != crc:
        return None
    return ptype, seq, payload
