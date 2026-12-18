# SPDX-FileCopyrightText: 2026 dx-li
# SPDX-License-Identifier: GPL-3.0-or-later

import board
import digitalio
import storage
import usb_cdc
import usb_hid
import usb_midi

# Always disable unused USB MIDI
usb_midi.disable()

# Safe Edit Mode switch:
# Connect GP15 (bottom-left corner pin) to GND (2 pins up from bottom-left)
# while plugging into Mac to re-enable CIRCUITPY drive and serial console.
edit_pin = digitalio.DigitalInOut(board.GP15)
edit_pin.direction = digitalio.Direction.INPUT
edit_pin.pull = digitalio.Pull.UP
edit_mode = not edit_pin.value
edit_pin.deinit()

if not edit_mode:
    storage.disable_usb_drive()
    usb_cdc.disable()

# Pure Android / Linux hid-multitouch USB HID Touch Screen descriptor
MT_TOUCH_DESCRIPTOR = bytes((
    0x05, 0x0D,        # Usage Page (Digitizer)
    0x09, 0x04,        # Usage (Touch Screen)
    0xA1, 0x01,        # Collection (Application)
    0x85, 0x01,        #   Report ID (1)
    0x09, 0x22,        #   Usage (Finger)
    0xA1, 0x02,        #   Collection (Logical)
    0x09, 0x42,        #     Usage (Tip Switch)
    0x15, 0x00,        #     Logical Minimum (0)
    0x25, 0x01,        #     Logical Maximum (1)
    0x75, 0x01,        #     Report Size (1)
    0x95, 0x01,        #     Report Count (1)
    0x81, 0x02,        #     Input (Data, Var, Abs)
    0x75, 0x07,        #     Report Size (7)
    0x95, 0x01,        #     Report Count (1)
    0x81, 0x03,        #     Input (Const, Var, Abs) - 7 bits padding (Byte 0)
    0x09, 0x51,        #     Usage (Contact Identifier)
    0x75, 0x08,        #     Report Size (8)
    0x95, 0x01,        #     Report Count (1)
    0x15, 0x00,        #     Logical Minimum (0)
    0x25, 0x05,        #     Logical Maximum (5)
    0x81, 0x02,        #     Input (Data, Var, Abs) - Byte 1
    0x05, 0x01,        #     Usage Page (Generic Desktop)
    0x09, 0x30,        #     Usage (X)
    0x75, 0x10,        #     Report Size (16)
    0x95, 0x01,        #     Report Count (1)
    0x15, 0x00,        #     Logical Minimum (0)
    0x26, 0xFF, 0x0F,  #     Logical Maximum (4095)
    0x35, 0x00,        #     Physical Minimum (0)
    0x46, 0xFF, 0x0F,  #     Physical Maximum (4095)
    0x81, 0x02,        #     Input (Data, Var, Abs) - Bytes 2-3 (X)
    0x09, 0x31,        #     Usage (Y)
    0x81, 0x02,        #     Input (Data, Var, Abs) - Bytes 4-5 (Y)
    0xC0,              #   End Collection (Logical)
    0x05, 0x0D,        #   Usage Page (Digitizer)
    0x09, 0x54,        #   Usage (Contact Count)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x05,        #   Logical Maximum (5)
    0x35, 0x00,        #   Physical Minimum (0)
    0x45, 0x00,        #   Physical Maximum (0)
    0x75, 0x08,        #   Report Size (8)
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x02,        #   Input (Data, Var, Abs) - Byte 6
    0xC0,              # End Collection (Application)
))

touch_device = usb_hid.Device(
    report_descriptor=MT_TOUCH_DESCRIPTOR,
    usage_page=0x0D,
    usage=0x04,
    report_ids=(1,),
    in_report_lengths=(7,),
    out_report_lengths=(0,),
)

usb_hid.enable((touch_device,))
