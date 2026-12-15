#!/bin/sh
# 自己テスト用の偽の Unity.Licensing.Client。FAKE_LIC=bad なら取れない(アカウントの名前入りの失敗の文を出す)
if [ "${FAKE_LIC:-ok}" = ok ]; then printf "Trying to activate all seats ...\nActivation processed successfully.\n\nSeat ID: 0-UnityPersonal\nStatus: [200] ASSIGN_SEAT\n"; else echo "Activation failed for $UNITY_EMAIL"; exit 1; fi
