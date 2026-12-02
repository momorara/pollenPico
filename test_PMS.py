# 簡易版

from machine import UART, Pin
import time

uart = UART(0, baudrate=9600, tx=Pin(0), rx=Pin(1))

while True:

    if uart.any():

        data = uart.read(32)

        if data and data[0] == 0x42 and data[1] == 0x4d:

            pm1  = data[10] * 256 + data[11]
            pm25 = data[12] * 256 + data[13]
            pm10 = data[14] * 256 + data[15]
            pm_all = pm1 + pm25 + pm10

            print("PM1.0 :", pm1)
            print("PM2.5 :", pm25)
            print("PM10  :", pm10)
            print("pm_all  :", pm_all)
            print()

    time.sleep(1)