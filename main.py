from machine import ADC, Pin, RTC
from lcd1602 import LCD
from config import WLAN_SSID, WLAN_PASS, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC
import network
from umqtt.simple import MQTTClient
import ntptime
import math
import time

# --- Sensor ---
adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)

R_STALY = 10000
R0 = 10000
T0 = 298.15
BETA = 3950
KOREKTA = -6.8     # an dein Thermometer angepasst

def temperatura():
    raw = sum(adc.read() for _ in range(10)) / 10
    if raw <= 0 or raw >= 4095:
        return None
    r_ntc = R_STALY * raw / (4095 - raw)
    t_k = 1 / (1 / T0 + math.log(r_ntc / R0) / BETA)
    return t_k - 273.15 + KOREKTA

# --- Display ---
lcd = LCD(rs=19, e=23, d4=27, d5=26, d6=25, d7=33)
STOPIEN = chr(223)

# --- WLAN verbinden ---
def wlan_verbinden(ssid, passwort, timeout=15):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if wlan.isconnected():
        return wlan
    wlan.disconnect()
    wlan.connect(ssid, passwort)
    
    
    lcd.clear()
    lcd.putstr("WLAN verbinden")
    punkte = 0

    start = time.time()
    while not wlan.isconnected():
        if time.time() - start > timeout:
            return None
        if punkte % 16 == 0:
            lcd.move_to(0, 1)
            lcd.putstr(" " * 16)
        lcd.move_to(punkte % 16, 1)
        lcd.putstr(".")
        punkte += 1
        time.sleep(0.5)
    return wlan

# --- Uhrzeit per NTP synchronisieren ---
def zeit_synchronisieren():
    try:
        ntptime.host = "de.pool.ntp.org"
        sek = ntptime.time()
        t = time.localtime(sek + 3600)
        RTC().datetime((t[0], t[1], t[2], t[6], t[3], t[4], t[5], 0))
        return True
    except OSError:
        return False
    

# --- MQTT verbinden ---
def mqtt_verbinden():
    try:
        client = MQTTClient(b"esp32-dariol", MQTT_BROKER, port=MQTT_PORT, keepalive=600)
        client.connect()
        print("MQTT verbunden:", MQTT_BROKER)
        return client
    except OSError as e:
        print("MQTT-Fehler:", e)
        return None
    

wlan = wlan_verbinden(WLAN_SSID, WLAN_PASS)
mqtt = None
lcd.clear()
if wlan:
    ip = wlan.ifconfig()[0]
    lcd.putstr("WLAN OK")
    lcd.move_to(0, 1)
    lcd.putstr(ip)
    print("WLAN verbunden, IP:", ip)
    if zeit_synchronisieren():
        print("Zeit synchronisiert:", time.localtime())
    else:
        print("NTP-Fehler")
    mqtt = mqtt_verbinden()
else:
    lcd.putstr("Kein WLAN!")
    lcd.move_to(0, 1)
    lcd.putstr("Offline-Modus")
    print("WLAN-Verbindung fehlgeschlagen - Offline-Modus")
time.sleep(3)

# --- Hauptprogramm ---
lcd.clear()
letzte_sendung = 0

while True:
    z = time.localtime()
    lcd.move_to(0, 0)
    lcd.putstr("{:02d}:{:02d}:{:02d}  {:02d}.{:02d}.".format(
        z[3], z[4], z[5], z[2], z[1]))
    t = temperatura()
    lcd.move_to(0, 1)
    if t is None:
        lcd.putstr("Blad czujnika   ")
    else:
        tekst = "Temp: {:.1f}{}C".format(t, STOPIEN)
        lcd.putstr("{:<16}".format(tekst))
    print(t)
    if mqtt and t is not None and time.time() - letzte_sendung >= 30:
        nachricht = "{:.1f}".format(t).encode()
        mqtt.publish(MQTT_TOPIC, nachricht)
        print("gesendet:", nachricht)
        letzte_sendung = time.time()
    time.sleep(1)