# 名前の無い並べた形を周期で決めた名前(to_unity.py の g = '…')が、総点検(SpaceHotelInspect.cs)の生き物の組 lifeG に入っていないか。入っていれば 1
# 2026-12-27 [2F〜7F] 総点検 r10 L596: その名前を aqf(小魚)にしていて、6F の浮き沈みする飾りを「当たり判定の中の生き物」と数えた
n=$(sed -n "s/.*for x in e\['per'\]): g = '\([a-z]*\)'.*/\1/p" "$1"); [ -n "$n" ] || { echo "to_unity.py に名前の決まりが無い"; exit 1; }
! grep "lifeG = new HashSet" "$2" | grep -q "\"$n\""
