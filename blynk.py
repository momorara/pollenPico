
# -*- coding: utf-8 -*-
"""
blynk.py
2026/11/03 Blynk Cloudへのデータ送信
2026/12/01 エラー対策・通信処理改善

Raspberry Pi Pico W / MicroPython

Blynk Cloud API:
- V10 : PM1.0
- V11 : PM2.5
- V12 : PM10
- V13 : PM合計

TKJ製作所

Copyright (c) 2026 TKJ製作所

MIT License
https://opensource.org/licenses/MIT

使用ライブラリ:
- MicroPython
- urequests
- Blynk Cloud API

外部ライブラリは各ライセンスに従います。
"""
import time
import gc
import urequests
import random
import config
import wifi_connect
import lib_NTP

# ============================================================
# Blynk設定
# ============================================================
try:
    BLYNK_AUTH = config.BLYNK_token()
except Exception as e:
    print("Blynk token error:", e)
    BLYNK_AUTH = None

SEND_INTERVAL = 60
MAX_RETRY = 3
RETRY_WAIT = 2

# ============================================================
# Blynkへ4項目を一括送信
# ============================================================
def send_data(pm1_av, pm25_av, pm10_av, pm_total):
    # トークン確認
    if not BLYNK_AUTH or BLYNK_AUTH == "your token":
        print("Blynk Auth Token未設定")
        return False

    response = None
    try:
        # 送信URL作成
        url = (
            "https://blynk.cloud/external/api/batch/update"
            "?token=" + str(BLYNK_AUTH)
            + "&V10=" + str(pm1_av)
            + "&V11=" + str(pm25_av)
            + "&V12=" + str(pm10_av)
            + "&V13=" + str(pm_total)
        )
    except Exception as e:
        print("Blynk URL error:", e)
        return False

    # 最大3回送信
    for attempt in range(1, MAX_RETRY + 1):
        response = None
        try:
            print("Blynk送信:", attempt, "/", MAX_RETRY)

            # HTTPS送信
            response = urequests.get(url)

            status = response.status_code

            if status == 200:
                print("Blynk一括送信成功")
                return True

            print("Blynk HTTP error:", status)

            # エラー内容を取得
            try:
                body = response.text
                print("HTTP response:", body[:200])
            except Exception as e:
                print("HTTP response read error:", e)

        except Exception as e:
            print("Blynk通信エラー:", e)

        finally:
            # HTTPレスポンスを必ず解放
            if response is not None:
                try:
                    response.close()
                except Exception as e:
                    print("Response close error:", e)
                response = None

            gc.collect()

        # 再送待ち
        if attempt < MAX_RETRY:
            print("再送待ち:", RETRY_WAIT, "秒")
            time.sleep(RETRY_WAIT)

    print("Blynk一括送信失敗")
    return False

# ============================================================
# 次の正分まで待機
# ============================================================
def wait_minute():
    try:
        now = time.localtime()
        wait_sec = SEND_INTERVAL - now[5]
        print("次の正分まで待つ", wait_sec, "秒")
        time.sleep(wait_sec)
    except Exception as e:
        print("Minute wait error:", e)
        time.sleep(1)

# ============================================================
# メイン（単独テスト専用）
# ============================================================
def main():
    print("Blynk test start")

    # Wi-Fi接続
    try:
        result = wifi_connect.connect()
        print("Wi-Fi connect:", result)
    except Exception as e:
        print("Wi-Fi connection error:", e)

    # NTP時刻合わせ
    try:
        lib_NTP.NTP_set()
    except Exception as e:
        print("NTP error:", e)

    # メインループ
    while True:
        try:
            # 次の正分まで待機
            wait_minute()

            print("送信開始:", time.localtime())

            # テスト用データ生成
            pm1_av = 25.1 + random.randint(1, 5)
            pm25_av = 40 + random.randint(1, 30)
            pm10_av = 50 + random.randint(1, 30)
            pm_total = random.randint(1, 10)

            print(
                "PM1.0:", pm1_av,
                "PM2.5:", pm25_av,
                "PM10:", pm10_av,
                "Total:", pm_total
            )

            # Wi-Fi状態確認
            try:
                wifi_connect.keep_alive()
            except Exception as e:
                print("Wi-Fi keep_alive error:", e)

            # Blynk送信
            start_time = time.ticks_ms()
            result = send_data(
                pm1_av,
                pm25_av,
                pm10_av,
                pm_total
            )
            elapsed_time = time.ticks_diff(
                time.ticks_ms(), start_time
            ) / 1000

            print("送信結果:", result)
            print("処理時間: {:.4f} 秒".format(elapsed_time))

            gc.collect()

        except KeyboardInterrupt:
            print("Blynk test stopped")
            break

        except Exception as e:
            print("Blynk Main error:", e)
            gc.collect()
            time.sleep(2)

# ============================================================
# 単独実行時のみテスト開始
# ============================================================
if __name__ == '__main__':
    main()
