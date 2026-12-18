# SPDX-FileCopyrightText: 2026 dx-li
# SPDX-License-Identifier: GPL-3.0-or-later

import board
import busio
import digitalio
import pulseio
import supervisor
import sys
import time

led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

STANDARD_BAUDS = [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200]

def closest_baud(us):
    if us <= 0:
        return 9600
    est = 1000000.0 / us
    return min(STANDARD_BAUDS, key=lambda b: abs(b - est))

def check_idle():
    p = digitalio.DigitalInOut(board.GP1)
    p.direction = digitalio.Direction.INPUT
    p.pull = digitalio.Pull.DOWN
    time.sleep(0.05)
    val = p.value
    p.deinit()
    return val

def pulse_detect():
    idle = check_idle()
    print(f"STATUS GP1_IDLE={'HIGH' if idle else 'LOW'}")
    print("MODE PULSE_DETECT: Tap/drag touchscreen now...")
    pulses = pulseio.PulseIn(board.GP1, maxlen=256, idle_state=idle)
    last_print = time.monotonic()
    while True:
        if supervisor.runtime.serial_bytes_available:
            ch = sys.stdin.read(1)
            pulses.deinit()
            return ch
        n = len(pulses)
        if n >= 16:
            time.sleep(0.15)
            pulses.pause()
            vals = [pulses[i] for i in range(len(pulses))]
            pulses.deinit()
            led.value = True
            valid = [v for v in vals if 4 <= v <= 20000]
            print("PULSES_US:", vals[:40])
            if valid:
                # Use 5th percentile / minimum non-glitch pulse width as 1-bit time
                s = sorted(valid)
                bit_us = s[min(2, len(s) - 1)]
                baud = closest_baud(bit_us)
                print(f"DETECTED bit_us={bit_us} est_baud={int(1000000/bit_us)} snapped_baud={baud}")
                time.sleep(0.1)
                led.value = False
                return baud
            led.value = False
            return 9600
        if time.monotonic() - last_print > 2.0:
            idle_now = check_idle_fast_hint = idle
            print(f"WAITING pulses={n} idle={'HIGH' if idle else 'LOW'}")
            last_print = time.monotonic()
        time.sleep(0.05)

def uart_sniff(baud):
    print(f"MODE UART_SNIFF baud={baud} (send 1=9600, 2=19200, 3=38400, 4=57600, 5=115200, p=pulse)")
    uart = busio.UART(tx=board.GP0, rx=board.GP1, baudrate=baud, timeout=0.02, receiver_buffer_size=512)
    buf = bytearray()
    last_rx = 0.0
    while True:
        if supervisor.runtime.serial_bytes_available:
            ch = sys.stdin.read(1)
            uart.deinit()
            return ch
        data = uart.read(64)
        now = time.monotonic()
        if data:
            led.value = True
            buf.extend(data)
            last_rx = now
        elif buf and (now - last_rx) > 0.03:
            hex_str = " ".join(f"{b:02X}" for b in buf)
            print(f"RX[{len(buf):2d}] {now:8.3f}: {hex_str}")
            buf = bytearray()
            led.value = False
        time.sleep(0.005)

print("PICO_SNIFFER_READY")
mode = "p"
baud_map = {"1": 9600, "2": 19200, "3": 38400, "4": 57600, "5": 115200, "6": 4800, "7": 2400}

while True:
    if mode == "p":
        res = pulse_detect()
        if isinstance(res, int):
            mode = res
        elif res in baud_map:
            mode = baud_map[res]
        else:
            mode = "p"
    else:
        cmd = uart_sniff(mode)
        if cmd in baud_map:
            mode = baud_map[cmd]
        elif cmd == "p":
            mode = "p"
