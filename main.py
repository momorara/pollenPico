
# -*- coding: utf-8 -*-
#!/usr/bin/python3
"""
PMS_03.py
2026/11/03 PMSデータを読み取りBlynkに送信
2026/11/22 lib_PMS7003の強化
2026/11/30 Thresholdの設定
2026/12/01 エラー対策・長時間連続稼働対策
"""
"""
TKJ製作所
Raspberry Pi Pico W 専用プログラム

Copyright (c) 2026 TKJ製作所

MIT License
https://opensource.org/licenses/MIT

使用ライブラリ:
- MicroPython
- urequests
- Blynk Cloud API

本プログラムはMIT Licenseに基づいて公開しています。
外部ライブラリは各ライセンスに従います。
"""
import time
import gc
import machine
import utime
import lib_LED
import wifi_onoff
import wifi_connect
import config
import lib_NTP
import lib_PMS7003
import blynk

# ============================================================
# 初期設定
# ============================================================
led1 = machine.Pin(14, machine.Pin.OUT)
led1.on()
time.sleep(2)
led1.off()
# Wi-Fi設定
SSID, PASS = config.ID_PASS()
# PM閾値
try:
    Threshold = int(config.Threshold())
except Exception as e:
    print("Threshold設定エラー:", e)
    Threshold = None
    print("閾値判定を無効にします")

# ============================================================
# LED制御
# ============================================================
def led_on():
    try:
        led1.on()
    except Exception as e:
        print("LED ON error:", e)

def led_off():
    try:
        led1.off()
    except Exception as e:
        print("LED OFF error:", e)

def led_toggle():
    try:
        lib_LED.LEDonoff()
    except Exception as e:
        print("LED toggle error:", e)

# ============================================================
# タイムスタンプ保存
# ============================================================
def time_stamp(no):
    try:
        # JSTに直す（日本はUTC+9）
        t = utime.time() + 9 * 60 * 60
        tm = utime.localtime(t)
        date_str = "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(
            tm[0], tm[1], tm[2], tm[3], tm[4], tm[5]
        )
        date_str += " " + str(no)
        print("現在日時TS:", date_str)
        mode = "w" if no == -1 else "a"
        with open("time_stamp.txt", mode) as f:
            f.write(date_str + "\n")
    except Exception as e:
        print("time_stamp error:", e)

# ============================================================
# 次の正分まで待機
# ============================================================
def exact_minute():
    try:
        now = utime.localtime()
        wait_sec = 60 - now[5]
        print(wait_sec, "秒")
        time.sleep(wait_sec)
    except Exception as e:
        print("exact_minute error:", e)
        time.sleep(1)

# ============================================================
# PMS7003測定
# ============================================================
def read_average():
    count = 0
    pm1_av = 0
    pm25_av = 0
    pm10_av = 0
    for i in range(10):
        try:
            result = lib_PMS7003.read_pms7003()
            if result is None or len(result) != 3:
                raise ValueError("PMS7003データ異常")
            pm1, pm25, pm10 = result
            pm1 = int(pm1)
            pm25 = int(pm25)
            pm10 = int(pm10)
            if pm1 < 0 or pm25 < 0 or pm10 < 0:
                raise ValueError("負の測定値")
            pm1_av += pm1
            pm25_av += pm25
            pm10_av += pm10
            count += 1
            print("測定:", i + 1, pm1, pm25, pm10)
        except Exception as e:
            print("PMS7003 read error:", e)
        led_toggle()
        # 次の測定まで待機
        time.sleep(4.8)
    if count == 0:
        print("PMS7003: 有効な測定データなし")
        return None
    pm1_av = int(pm1_av / count)
    pm25_av = int(pm25_av / count)
    pm10_av = int(pm10_av / count)
    pm_total = pm1_av + pm25_av + pm10_av
    print("平均値:", pm1_av, pm25_av, pm10_av, pm_total, count)
    return pm1_av, pm25_av, pm10_av, pm_total

# ============================================================
# Wi-Fi接続確認
# ============================================================
def wifi_check():
    try:
        result = wifi_connect.keep_alive()
        print("Wi-Fi keep_alive:", result)
        return True
    except Exception as e:
        print("Wi-Fi keep_alive error:", e)
        return False

# ============================================================
# Blynk送信
# ============================================================
def blynk_send(pm1, pm25, pm10, pm_total):
    try:
        led_on()
        lib_LED.LEDon()
        result = blynk.send_data(pm1, pm25, pm10, pm_total)
        print("Blynk send:", result)
    except Exception as e:
        print("Blynk send error:", e)
    finally:
        led_off()
        try:
            lib_LED.LEDoff()
        except Exception as e:
            print("LED off error:", e)

# ============================================================
# メイン処理
# ============================================================
def main():
    for i in range(3):
        led_toggle()
    # Wi-Fi接続
    try:
        ip_add = wifi_onoff.wifi_onoff('on')
        print("ip:", ip_add)
    except Exception as e:
        print("Wi-Fi connection error:", e)
    # NTP時刻合わせ
    try:
        lib_NTP.NTP_set()
    except Exception as e:
        print("NTP error:", e)
    led_toggle()
    try:
        lib_LED.end_LED()
    except Exception as e:
        print("LED end error:", e)
    # 次の正分まで待つ
    exact_minute()
    while True:
        try:
            # PMS7003から10回測定して平均値を取得
            data = read_average()
            # 次の正分まで待つ
            exact_minute()
            if data is None:
                print("測定失敗: Blynk送信をスキップ")
                gc.collect()
                continue
            pm1_av, pm25_av, pm10_av, pm_total = data
            # Wi-Fi状態を確認
            wifi_check()
            # Blynkへ送信
            blynk_send(pm1_av, pm25_av, pm10_av, pm_total)
            # 閾値を超えるとLEDが点灯
            if Threshold is not None and pm_total > Threshold:
                led_on()
                print("PM閾値超過:", pm_total, ">", Threshold)
            else:
                led_off()
            # ガーベージコレクション
            gc.collect()
        except Exception as e:
            print("Main loop error:", e)
            # エラー時にLEDを消灯
            led_off()
            try:
                lib_LED.LEDoff()
            except Exception:
                pass
            gc.collect()
            time.sleep(2)

if __name__ == '__main__':
    main()
