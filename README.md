# Elo SmartSet Serial Touchscreen → USB Multi-Touch Bridge (Raspberry Pi Pico)

Turn legacy **VGA + RJ45 / serial KTV & POS touchscreen monitors** (speaking the 10-byte **Elo SmartSet `0x55 0x54`** protocol) into a plug-and-play **USB HID Multi-Touch Touchscreen** for **Android** (including **InAndOn / Aceume** karaoke boxes), **Linux**, and **Windows**—using a \$7 **Raspberry Pi Pico** running **CircuitPython**, with **zero soldering** and **no opening the monitor**.

---

## Why This Exists

Many older KTV/karaoke and Point-of-Sale (POS) touchscreen monitors have a VGA port for video and a captive cable ending in an **RJ45 ("Ethernet-looking") plug** for touch. It is **not** Ethernet—it usually carries **5V TTL** or **RS-232** serial touch data on brand-specific pins.

Modern Android devices (and Android karaoke machines like InAndOn) don't support arbitrary serial pinouts or legacy serial touch controllers out of the box, and many reject USB composite devices or absolute-mouse adapters.

This project uses a **Raspberry Pi Pico** to:
1. **Sniff & auto-detect** the baud rate and raw serial packets of an unknown monitor (`sniffer_code.py`).
2. **Translate** 10-byte **Elo SmartSet (`0x55 0x54`)** packets into a **pure, single-interface USB HID Multi-Touch Digitizer (`Usage Page 0x0D / Usage 0x04`)** (`boot.py` + `code.py`) that Android's `hid-multitouch` / `InputFlinger` recognizes natively—with no flash drive or serial interfaces exposed during normal use.

---

## Hardware Needed (Zero Soldering)

- **Raspberry Pi Pico H** *(RP2040 with pre-soldered headers)* + **Micro-USB data cable**
- **3.3V–5V Bi-Directional Logic Level Shifter** *(pre-soldered headers)* — required if your monitor outputs **5V TTL** *(for **RS-232 `±12V`** monitors, use a **MAX3232 RS-232-to-TTL** module instead)*
- **RJ45 Female to 8-Pin Screw Terminal Breakout** *(to access pins 1–8 without cutting the monitor's cable)*
- **Dupont Jumper Wires** *(Male–Female and Female–Female)*
- **Digital Multimeter** *(for safely identifying your monitor's pinout first)*

---

## Step 1: Identify Your Monitor's RJ45 Pinout (Do This First!)

> **Warning:** Do **not** plug an unknown RJ45 touch cable into an Ethernet router/switch, and do **not** wire unknown pins directly to a 3.3V Raspberry Pi Pico—some monitors put `5V`, `12V`, or `±12V` RS-232 on RJ45 pins.

1. Power the monitor ON and plug its RJ45 touch cable into the **RJ45 Female screw terminal**.
2. Set a multimeter to **DC Voltage (`20V`)**, hold the black probe on the **metal shell of the VGA connector** (Ground), and probe **Pins 1–8** one by one while tapping the screen:
   - **Continuity (beep) to VGA metal shell** → **`GND`**
   - **`+5V` idle that drops when touched** → **5V TTL `TX`** *(use the 3.3V–5V Level Shifter)*
   - **`+3.3V` idle that drops when touched** → **3.3V TTL `TX`** *(can connect directly to Pico `GP1`)*
   - **`-5V` to `-12V` idle that jumps when touched** → **RS-232 `TX`** *(use a MAX3232 converter)*
   - **Steady `+5V` / `+12V`** → Power rail *(leave disconnected)*

### Example Pinout (Measured on an Unbranded KTV VGA+RJ45 Monitor)

| RJ45 Pin | Measured Voltage | Role |
| :---: | :--- | :--- |
| `1` | `+5.12V` (steady) | Power / pull-up *(leave disconnected)* |
| `2` | `0V` | Unused |
| **`3`** | **`+5.12V` (drops on touch)** | **`TX` — 5V TTL Serial Data Out** |
| `4` | `0V` | Unused |
| `5` | `+5.12V` (steady) | Power / pull-up *(leave disconnected)* |
| `6` | `0V` | Unused |
| **`7`** | **`0V` (continuity to VGA GND)** | **`GND`** |
| `8` | `0V` | Unused |

---

## Step 2: Wiring (5V TTL Monitor → Level Shifter → Raspberry Pi Pico)

```mermaid
flowchart LR
    Mon["Monitor RJ45 Plug"] --> Brk["RJ45 Female Screw Terminal"]
    Brk -- "TX (5V TTL, e.g. Pin 3)" --> HV1["Level Shifter HV1"]
    HV1 --> LV1["Level Shifter LV1 (3.3V)"]
    LV1 --> GP1["Pico GP1 (UART0 RX)"]
    Brk -- "GND (e.g. Pin 7)" --> PGND["Pico GND"]
    Pico["Raspberry Pi Pico (CircuitPython)"] -- "USB" --> Host["Android / InAndOn / Linux / Windows"]
```

Hold the **Raspberry Pi Pico** with the **Micro-USB port at the TOP**:

| From | Wire Type | To |
| :--- | :--- | :--- |
| **Pico `VBUS`** *(top-right, 1st pin)* | Female–Female | **Level Shifter `HV`** |
| **Pico `3V3`** *(top-right, 5th pin)* | Female–Female | **Level Shifter `LV`** |
| **Pico `GND`** *(top-right, 3rd pin)* | Female–Female | **Level Shifter `GND`** *(HV side)* |
| **Pico `GND`** *(top-left, 8th pin)* | Female–Female | **Level Shifter `GND`** *(LV side)* |
| **Monitor `GND`** *(e.g., RJ45 Pin `7`)* | Male–Female | **Pico `GND`** *(top-left, 3rd pin)* |
| **Monitor `TX`** *(e.g., RJ45 Pin `3`)* | Male–Female | **Level Shifter `HV1`** |
| **Level Shifter `LV1`** | Female–Female | **Pico `GP1`** *(top-left, 2nd pin)* |

*(Leave all other RJ45 pins completely disconnected.)*

---

## Step 3: Flash CircuitPython & Install the Bridge

1. Hold the white **`BOOTSEL`** button on the Raspberry Pi Pico while plugging it into your computer → it mounts as **`RPI-RP2`**.
2. Download the latest stable **CircuitPython `.uf2`** for **Raspberry Pi Pico** from [circuitpython.org/board/raspberry_pi_pico](https://circuitpython.org/board/raspberry_pi_pico/) and copy it onto `RPI-RP2`. It will reboot as **`CIRCUITPY`**.
3. *(Optional — if you haven't verified your monitor's protocol yet)* Copy `sniffer_code.py` to `CIRCUITPY/code.py`, open the Pico's USB serial console, and tap the screen. It uses `pulseio.PulseIn` to **auto-detect the exact baud rate** and streams timestamped hex packets so you can confirm whether your monitor sends Elo SmartSet (`55 54 ...`).
4. Copy **`boot.py`** and **`code.py`** from this repository onto **`CIRCUITPY`**, then unplug and replug the Pico.
5. Plug the Pico into your **Android device / InAndOn karaoke machine** and test!

---

## Important Android / InAndOn Notes

- **Use the right USB port on InAndOn karaoke machines:** Not all USB ports on InAndOn Android boxes bind USB HID input devices (some ports are reserved for USB drives/song imports). Plug the Pico into the **same USB port where a standard USB mouse works**. If you want both a mouse and touchscreen at once, put a passive USB hub on that port.
- **Why `boot.py` hides `CIRCUITPY` and USB Serial:** Composite USB devices (Mass Storage + CDC Serial + HID) frequently confuse Android KTV boxes. `boot.py` disables mass storage, serial, and MIDI during normal boot so the host sees a **pure single-interface `HID@0` Multi-Touch Screen (`0x0D / 0x04`)**.
- **Linux `hid-multitouch` touch-up detail:** `code.py` sends `Contact Count = 1` with `Tip Switch = 0` on finger lift-off (not `Contact Count = 0`), ensuring Linux/Android `hid-multitouch` cleanly releases `ABS_MT_TRACKING_ID` instead of leaving touches stuck down.

### LED Status Guide
- **3 fast green blinks on plug-in:** `code.py` started normally.
- **Solid green while touching, OFF when lifted:** Working normally.
- **Stuck solid green after first tap:** The host USB port isn't polling HID (try a different USB port, such as the mouse port).

---

## Calibration & Entering "Edit Mode" Later

Because `CIRCUITPY` is hidden during normal use, `boot.py` includes a safe hardware **Edit Mode** switch:

1. Unplug the Pico.
2. Connect **1 Female–Female jumper wire** between **`GP15`** *(very bottom-left corner pin, Pin 20)* and **`GND`** *(2 pins up from bottom-left, Pin 18)*.
3. Plug the Pico into your computer — **`CIRCUITPY`** and the USB serial console mount normally.
4. Edit the orientation/calibration constants at the top of `code.py`:
   ```python
   SWAP_XY = False
   INVERT_X = False
   INVERT_Y = False
   X_MIN, X_MAX = 0, 4095
   Y_MIN, Y_MAX = 0, 4095
   ```
5. Eject `CIRCUITPY`, remove the `GP15`–`GND` jumper wire, and plug back into your Android / karaoke machine.

*(Full recovery: holding `BOOTSEL` on plug-in always brings back `RPI-RP2`.)*

---

## Decoded Elo SmartSet Protocol Reference

Standard 10-byte Elo SmartSet packet (`9600` baud, 8N1):

| Byte | Value / Meaning |
| :---: | :--- |
| `0` | `0x55` (`'U'` sync header) |
| `1` | `0x54` (`'T'` touch packet) |
| `2` | Status: `0x81` = Initial Touch, `0x82` = Stream/Hold, `0x84` = Untouch |
| `3–4` | `X` coordinate (12-bit unsigned little-endian, `0–4095`) |
| `5–6` | `Y` coordinate (12-bit unsigned little-endian, `0–4095`) |
| `7–8` | `Z` / pressure (`0xFF 0x00`) |
| `9` | Checksum: `(0xAA + sum(bytes[0..8])) & 0xFF` |

---

## License

Copyright (c) 2026 `dx-li`. Licensed under the **GNU General Public License v3.0 or later (`GPL-3.0-or-later`)** — see [LICENSE](LICENSE).

Anyone is free to use, study, and modify this driver, but any redistributed or derivative versions must remain open source under GPLv3 with attribution.
