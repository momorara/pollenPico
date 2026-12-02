"""
 2026/11/3
  LEDテスト
"""
import machine
import time

led1 = machine.Pin(14, machine.Pin.OUT)

def LED1onoff():
    led1.on()
    time.sleep(.2)
    led1.off()
    time.sleep(.5)
    
def main():
    for _ in range(5):
        LED1onoff()


if __name__=='__main__':
    main()
