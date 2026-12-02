# -*- coding: utf-8 -*-
#!/usr/bin/python3
"""
ID PASS LINE_token
2023/5/7    lib化
2023/5/20   名称をconfig.pyとする
            測定周期を追加
2023/6/10   wifi 使用/不使用を追加
2023/6/19   補正値を持つ
v1.0
2024/09/08  mail追加 2
2026/11/16  PMS用に変更
2026/11/30  Thresholdの設定
"""
def BLYNK_token():
    BLYNK_AUTH = 'Your_Token'  # Blynkの認証トークン
    BLYNK_AUTH = 'WMDLGpYkPCMsrJZEmtd9vi277I8dcXmI' 
    return BLYNK_AUTH

def ID_PASS():
    # wifiのssidとパスワード
    # あなたのwifiの設定に変更してください。
    ssid        = 'your ssid'
    password    = 'your password'

    #  ソーズ
    ssid        = 'TKJ'
    password    = '19601121'
    # izumo
    # ssid        = 'snow4'
    # password    = '0728244490'
    return ssid,password

def Threshold():
    # pollenの閾値設定値
    return 50

def main():
    print(BLYNK_token())
    print(ID_PASS())
    print(Threshold())

if __name__=='__main__':
    main()