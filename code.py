# SPDX-FileCopyrightText: 2026 dx-li
# SPDX-License-Identifier: GPL-3.0-or-later

import board
import busio
import digitalio
import struct
import time
import usb_hid

# --- Calibration & Orientation Settings ---
SWAP_XY = False
INVERT_X = False
INVERT_Y = False
X_MIN, X_MAX = 0, 4095
Y_MIN, Y_MAX = 0, 4095

# --- Onboard LED (3 fast blinks on startup) ---
led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT
for _ in range(3):
    led.value = True
    time.sleep(0.08)
    led.value = False
    time.sleep(0.08)

# --- Find our custom USB HID Multi-Touch Screen device ---
touch_hid = None
for dev in usb_hid.devices:
    if dev.usage_page == 0x0D and dev.usage == 0x04:
        touch_hid = dev
        break

# --- Elo SmartSet 10-byte UART (9600 8N1 on GP1 RX) ---
uart = busio.UART(
    tx=board.GP0,
    rx=board.GP1,
    baudrate=9600,
    timeout=0.01,
    receiver_buffer_size=512,
)

def map_coord(val, vmin, vmax, invert):
    if vmax <= vmin:
        return 0
    if val < vmin:
        val = vmin
    elif val > vmax:
        val = vmax
    out = int((val - vmin) * 4095 / (vmax - vmin))
    if invert:
        out = 4095 - out
    return out

def send_mt_touch(down, x, y):
    if touch_hid is None:
        return
    # tip=1 on down/hold, tip=0 on lift; contact_id=0; contact_count=1 so
    # Linux hid-multitouch processes both down and lift frames cleanly.
    tip = 1 if down else 0
    report = struct.pack("<BBHHB", tip, 0, x, y, 1)
    try:
        touch_hid.send_report(report)
    except Exception:
        pass

buf = bytearray()
is_touching = False
last_x = 0
last_y = 0
last_pkt_time = 0.0

while True:
    data = uart.read(64)
    now = time.monotonic()

    if data:
        buf.extend(data)
        while len(buf) >= 10:
            # Sync on Elo SmartSet Touch header: 0x55 ('U'), 0x54 ('T')
            if buf[0] != 0x55 or buf[1] != 0x54:
                buf = buf[1:]
                continue

            pkt = buf[:10]
            checksum = (0xAA + sum(pkt[:9])) & 0xFF
            if checksum != pkt[9]:
                buf = buf[1:]
                continue

            buf = buf[10:]

            status = pkt[2]
            raw_x = pkt[3] | (pkt[4] << 8)
            raw_y = pkt[5] | (pkt[6] << 8)

            if SWAP_XY:
                raw_x, raw_y = raw_y, raw_x

            x = map_coord(raw_x, X_MIN, X_MAX, INVERT_X)
            y = map_coord(raw_y, Y_MIN, Y_MAX, INVERT_Y)

            down = bool(status & 0x03)

            if down:
                is_touching = True
                last_x, last_y = x, y
                last_pkt_time = now
                led.value = True
                send_mt_touch(True, x, y)
            else:
                is_touching = False
                last_x, last_y = x, y
                led.value = False
                send_mt_touch(False, x, y)

    # Watchdog: release touch if stream stops unexpectedly
    if is_touching and (now - last_pkt_time) > 0.25:
        is_touching = False
        led.value = False
        send_mt_touch(False, last_x, last_y)

    time.sleep(0.002)
