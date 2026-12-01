#!/usr/bin/env python3
"""Decodes Android's persisted telephony metrics (persist_atoms.pb) without a protobuf dependency.

Shows per received SMS the path (CS or IMS) and errors, plus IMS registration times
and terminations. The data reaches back to the last statsd pull, on GSIs often months.
Field numbers from AOSP frameworks/opt/telephony/proto/src/persist_atoms.proto.

Get the file (root):
  adb shell 'su -c "cat /data/user_de/0/com.android.phone/files/persist_atoms.pb"' > persist_atoms.pb
Usage: persist_atoms.py persist_atoms.pb
"""
import datetime as dt
import sys

TECH = {0: "?", 1: "CS", 2: "CS-3GPP2", 3: "IMS"}
RAT = {0: "?", 2: "EDGE", 3: "UMTS", 13: "LTE", 16: "GSM", 18: "IWLAN", 20: "NR"}
ERROR = {0: "OK", 1: "GENERIC", 2: "NO_MEMORY", 3: "NOT_SUPPORTED"}
SMS_TYPE = {0: "normal", 1: "SMS-PP", 2: "VM-Ind", 3: "Type0", 4: "WAP-Push"}
PULLS = {6: "incoming_sms", 18: "ims_registration_termination", 20: "ims_registration_stats"}


def varint(buf, i):
    result = shift = 0
    while True:
        byte = buf[i]
        i += 1
        result |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80:
            return result, i


def fields(buf):
    i, out = 0, []
    while i < len(buf):
        key, i = varint(buf, i)
        number, wire = key >> 3, key & 7
        if wire == 0:
            value, i = varint(buf, i)
        elif wire == 1:
            value, i = int.from_bytes(buf[i:i + 8], "little"), i + 8
        elif wire == 2:
            length, i = varint(buf, i)
            value, i = buf[i:i + length], i + length
        elif wire == 5:
            value, i = int.from_bytes(buf[i:i + 4], "little"), i + 4
        else:
            raise ValueError(f"unknown wire type {wire}")
        out.append((number, value))
    return out


def ts(ms):
    return dt.datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M") if ms else "-"


def hours(msg, field):
    return f"{msg.get(field, 0) / 3_600_000:7.1f}h"


def main():
    top = fields(open(sys.argv[1], "rb").read())
    for number, value in top:
        if number in PULLS:
            print(f"Last statsd pull {PULLS[number]}: {ts(value)}")

    print("\n=== IncomingSms ===")
    for number, value in top:
        if number == 5:
            m = dict(fields(value))
            print(f"  path={TECH.get(m.get(2, 0))} rat={RAT.get(m.get(3, 0), m.get(3, 0))} "
                  f"type={SMS_TYPE.get(m.get(4, 0))} parts={m.get(6, 0)}/{m.get(5, 0)} "
                  f"error={ERROR.get(m.get(8, 0), m.get(8))} blocked={m.get(7, 0)} count={m.get(15, 1)}")

    print("\n=== ImsRegistrationStats ===")
    for number, value in top:
        if number == 19:
            m = dict(fields(value))
            print(f"  rat={RAT.get(m.get(3, 0), m.get(3, 0)):6} registered={hours(m, 4)} "
                  f"sms_capable={hours(m, 7)} sms_available={hours(m, 8)} "
                  f"unregistered={hours(m, 14)} last={ts(m.get(10001, 0))}")

    print("\n=== ImsRegistrationTermination ===")
    for number, value in top:
        if number == 17:
            m = dict(fields(value))
            text = m.get(7, b"")
            text = text.decode(errors="replace") if isinstance(text, bytes) else ""
            print(f"  rat={RAT.get(m.get(3, 0), m.get(3, 0)):6} setup_failed={m.get(4, 0)} "
                  f"reason={m.get(5, 0)} extra={m.get(6, 0)} count={m.get(8, 1)} "
                  f"last={ts(m.get(10001, 0))} '{text}'")


if __name__ == "__main__":
    main()
