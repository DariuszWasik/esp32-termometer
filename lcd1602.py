from machine import Pin
import time

class LCD:
    def __init__(self, rs, e, d4, d5, d6, d7):
        self.rs = Pin(rs, Pin.OUT)
        self.e = Pin(e, Pin.OUT)
        self.data = [Pin(p, Pin.OUT) for p in (d4, d5, d6, d7)]
        self.rs.value(0)
        self.e.value(0)
        time.sleep_ms(50)
        for _ in range(3):
            self._write4(0x03)
            time.sleep_ms(5)
        self._write4(0x02)
        self.command(0x28)
        self.command(0x0C)
        self.command(0x06)
        self.clear()

    def _pulse(self):
        self.e.value(1)
        time.sleep_us(1)
        self.e.value(0)
        time.sleep_us(50)

    def _write4(self, nibble):
        for i in range(4):
            self.data[i].value((nibble >> i) & 1)
        self._pulse()

    def _send(self, value, rs):
        self.rs.value(rs)
        self._write4(value >> 4)
        self._write4(value & 0x0F)

    def command(self, cmd):
        self._send(cmd, 0)
        if cmd in (0x01, 0x02):
            time.sleep_ms(2)

    def clear(self):
        self.command(0x01)

    def move_to(self, col, row):
        self.command(0x80 | (col + (0x40 if row else 0)))

    def putstr(self, text):
        for ch in text:
            self._send(ord(ch), 1)