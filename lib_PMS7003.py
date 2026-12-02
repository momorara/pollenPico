
# -*- coding: utf-8 -*-
"""
lib_PMS7003.py
2026/11/22 PMS7003 for Raspberry Pi Pico / Pico W
2026/12/01 UART受信処理・エラー対策強化

UART0:
  GP0 = TX
  GP1 = RX

PMS7003:
  TXD -> GP1
  RXD -> 未接続
  VCC -> VBUS(5V)
  GND -> GND

TKJ製作所
Raspberry Pi Pico W 専用プログラム

Copyright (c) 2026 TKJ製作所

MIT License
https://opensource.org/licenses/MIT

使用ライブラリ:
- MicroPython

外部ライブラリは各ライセンスに従います。
"""
from machine import UART, Pin
import time
import gc

# ============================================================
# UART設定
# ============================================================
UART_ID = 0
BAUDRATE = 9600
FRAME_SIZE = 32
HEADER = b'\x42\x4D'
DATA_LENGTH = b'\x00\x1C'
READ_TIMEOUT = 1000
UART_TIMEOUT = 100
UART_TIMEOUT_CHAR = 20
MAX_BUFFER_SIZE = 256
READ_CHUNK_SIZE = 64

# ============================================================
# UART初期化
# ============================================================
uart = None
rx_buffer = bytearray()

def uart_init():
    global uart
    try:
        uart = UART(
            UART_ID,
            baudrate=BAUDRATE,
            tx=Pin(0),
            rx=Pin(1),
            timeout=UART_TIMEOUT,
            timeout_char=UART_TIMEOUT_CHAR
        )
        print("PMS7003 UART initialized")
        return True
    except Exception as e:
        print("PMS7003 UART init error:", e)
        uart = None
        return False

# ============================================================
# UART再初期化
# ============================================================
def uart_reset():
    global rx_buffer
    try:
        rx_buffer = bytearray()
        if uart_init():
            return True
    except Exception as e:
        print("PMS7003 UART reset error:", e)
    return False

# ============================================================
# バッファサイズ管理
# ============================================================
def buffer_check():
    global rx_buffer
    try:
        if len(rx_buffer) > MAX_BUFFER_SIZE:
            print("PMS7003 buffer overflow")
            rx_buffer = bytearray(rx_buffer[-64:])
    except Exception as e:
        print("PMS7003 buffer error:", e)
        rx_buffer = bytearray()

# ============================================================
# UARTデータ受信
# ============================================================
def uart_receive():
    global uart, rx_buffer
    try:
        if uart is None:
            if not uart_init():
                return False
        available = uart.any()
        if available <= 0:
            return False
        size = min(available, READ_CHUNK_SIZE)
        data = uart.read(size)
        if data:
            rx_buffer.extend(data)
            buffer_check()
            return True
    except Exception as e:
        print("PMS7003 UART read error:", e)
        uart_reset()
        return False
    return False

# ============================================================
# PMS7003フレーム解析
# ============================================================

def frame_parse():
    global rx_buffer
    try:
        result = None
        while len(rx_buffer) >= 2:
            # ヘッダ探索
            pos = rx_buffer.find(HEADER)
            if pos < 0:
                # 最後の0x42だけ保持
                if rx_buffer[-1] == 0x42:
                    rx_buffer = bytearray(b'\x42')
                else:
                    rx_buffer = bytearray()
                break
            # ヘッダより前を削除
            if pos > 0:
                rx_buffer = bytearray(rx_buffer[pos:])
            # フレームが揃っていない場合
            if len(rx_buffer) < FRAME_SIZE:
                break
            # データ長確認
            if rx_buffer[2:4] != DATA_LENGTH:
                rx_buffer = bytearray(rx_buffer[1:])
                continue
            # チェックサム確認
            checksum = (rx_buffer[30] << 8) | rx_buffer[31]
            calc = sum(rx_buffer[:30])
            if checksum != calc:
                rx_buffer = bytearray(rx_buffer[1:])
                continue
            # データ抽出
            pm1 = (rx_buffer[10] << 8) | rx_buffer[11]
            pm25 = (rx_buffer[12] << 8) | rx_buffer[13]
            pm10 = (rx_buffer[14] << 8) | rx_buffer[15]
            # 読み取り済みフレームを削除
            rx_buffer = bytearray(rx_buffer[FRAME_SIZE:])
            # 最新の正常な測定値を保持
            result = (pm1, pm25, pm10)
        return result
    except Exception as e:
        print("PMS7003 frame parse error:", e)
        rx_buffer = bytearray()
        return None


# ============================================================
# PMS7003データ読込
# ============================================================
def read_data():
    try:
        start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), start) < READ_TIMEOUT:
            uart_receive()
            result = frame_parse()
            if result is not None:
                return result
            time.sleep_ms(10)
        return 0, 0, 0
    except Exception as e:
        print("PMS7003 read error:", e)
        return 0, 0, 0

# ============================================================
# PMS7003データ読込（再試行）
# ============================================================
def read_pms7003():
    try:
        pm1, pm25, pm10 = read_data()
        if pm1 == 0 and pm25 == 0 and pm10 == 0:
            time.sleep_ms(500)
            pm1, pm25, pm10 = read_data()
        return pm1, pm25, pm10
    except Exception as e:
        print("PMS7003 read_pms7003 error:", e)
        return 0, 0, 0

# ============================================================
# メイン（単独テスト専用）
# ============================================================
def main():
    print("PMS7003 standalone test start")
    error_count = 0
    while True:
        try:
            pm1, pm25, pm10 = read_pms7003()
            if pm1 == 0 and pm25 == 0 and pm10 == 0:
                error_count += 1
                print("PMS7003: waiting data", error_count)
                if error_count % 10 == 0:
                    gc.collect()
                time.sleep_ms(500)
                continue
            error_count = 0
            total = pm1 + pm25 + pm10
            print("--------------------")
            print("PM1.0 :", pm1)
            print("PM2.5 :", pm25)
            print("PM10  :", pm10)
            print("total :", total)
            if total < 40:
                print("Air : GOOD")
            elif total < 50:
                print("Air : NORMAL")
            else:
                print("Air : BAD")
            gc.collect()
        except KeyboardInterrupt:
            print("PMS7003 stopped")
            break
        except Exception as e:
            error_count += 1
            print("PMS7003 Main error:", e)
            if error_count % 10 == 0:
                uart_reset()
                gc.collect()
            time.sleep_ms(1000)

# ============================================================
# モジュール読み込み時にUART初期化
# ============================================================
uart_init()

# 単独実行時のみテスト開始
if __name__ == '__main__':
    main()
