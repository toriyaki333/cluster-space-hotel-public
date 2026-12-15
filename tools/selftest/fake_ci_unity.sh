#!/bin/sh
# 自己テスト用の偽の Unity(tools/ci/unity_diag.sh 用)。呼ばれた引数を FAKE_LOG に書き、引数を見て本物のまねをする:
#   -returnlicense: ログに返した印 / SpaceHotelCi.Prepare: 色空間を Linear で保存 / SpaceHotelCi.Run: FAKE_MODE=ok なら撮った物と終わりの印
# Run の時はログにパスワードを書く(Unity が引数やアカウントをログに書くまね。unity_diag.sh が消すかを確かめる)
P=""; L=""; M=""; prev=""
for a in "$@"; do case "$prev" in -projectPath) P=$a;; -logFile) L=$a;; -executeMethod) M=$a;; esac; prev=$a; done
echo "call $M $*" | sed "s/${UNITY_PASSWORD:-@@none@@}/PW/g" >> "$FAKE_LOG"
case " $* " in *" -returnlicense "*) echo "Successfully returned the entitlement license" > "$L"; exit 0;;   SpaceHotel.SpaceHotelCluster.Check)
    SS=$SPACEHOTEL_SS; D="$SS/Unity_cluster"; mkdir -p "$D"
    printf 'cluster に上げる前の確かめ(上げない): 向け %s\n全体: 1 秒 / 結果: %s\n' "${CLUSTER_PLATFORM:-?}" "${FAKE_MODE:-ok}" > "$D/cluster_report.txt"; echo done > "$SS/run_diag_done.txt" ;;
esac
case "$M" in
  SpaceHotel.SpaceHotelCi.Prepare) mkdir -p "$P/ProjectSettings"; echo "  m_ActiveColorSpace: 1" > "$P/ProjectSettings/ProjectSettings.asset"; echo prepared > "$L" ;;
  SpaceHotel.SpaceHotelCi.Run)
    echo "user ${UNITY_EMAIL:-} pass ${UNITY_PASSWORD:-}" > "$L"
    [ "${FAKE_MODE:-ok}" = ok ] || exit 1
    SS=$SPACEHOTEL_SS; D="$SS/Unity_1F_diag"; mkdir -p "$D"
    printf '時間(実測の秒 / 目標):\n  撮る 04: 0.1 / 2.5\n\n本文\n' > "$D/diag_report.txt"; printf 'x' > "$D/04_A.jpg"
    echo "ci" > "$CI_OUT/ci_project.txt"; echo done > "$SS/run_diag_done.txt" ;;
  SpaceHotel.SpaceHotelFloors.RunCi)
    SS=$SPACEHOTEL_SS; D="$SS/Unity_floors"; mkdir -p "$D"
    printf '階ごと\n4項目の表\n| 場所 | 階 | 名前 | 形 | 色 | 明るさ | 物 |\n| 03 | 2F | a | 形 0.611 | 色 23.1 | 明るさ -18.2 | 物 ずれ(0,5)・違うマス 3/32 |\n' > "$D/floors_report.txt"; printf 'x' > "$D/03_2F_a.jpg"; echo done > "$SS/run_diag_done.txt" ;;
  SpaceHotel.SpaceHotelCluster.Check)
    SS=$SPACEHOTEL_SS; D="$SS/Unity_cluster"; mkdir -p "$D"
    printf 'cluster に上げる前の確かめ(上げない): 向け %s\n全体: 1 秒 / 結果: %s\n' "${CLUSTER_PLATFORM:-?}" "${FAKE_MODE:-ok}" > "$D/cluster_report.txt"; echo done > "$SS/run_diag_done.txt" ;;
  SpaceHotel.SpaceHotelClusterUpload.Register)
    echo "token ${CLUSTER_ACCESS_TOKEN:-}" > "$L"
    SS=$SPACEHOTEL_SS; D="$SS/Unity_cluster"; mkdir -p "$D"
    printf 'cluster: 新しいワールドを登録する\n止まった: x %s\n全体: 1 秒 / 結果: ok\n' "${CLUSTER_ACCESS_TOKEN:-}" > "$D/cluster_report.txt"; printf 'VENUE=v1\nGROUP=g1\n' > "$CI_OUT/cluster_ids.txt"; echo done > "$SS/run_diag_done.txt" ;;
esac
