# 元のモデル(gltf・glb)にある絵の数より、出した物(glb)の絵が少なければ失敗にする(2026-12-20 指示 20261220174500145)。
# 色を変えた版で元の絵(布の柄など)を本人に聞かずに外したミス(「困るよ勝手にはがさないで」)の見張り。外すなら先に本人に聞き、設定に allowDrop を書く
# 使い方: python3 tools/models/image_guard.py 元.gltf 出した1.glb [出した2.glb ...]
import json, struct, sys

def images(p):
    b = open(p, 'rb').read()
    if b[:4] == b'glTF':
        n = struct.unpack_from('<I', b, 12)[0]
        j = json.loads(b[20:20 + n])
    else:
        j = json.loads(b)
    return len(j.get('images', []))

def main(a):
    want = images(a[0]); bad = 0
    for p in a[1:]:
        n = images(p); ok = n >= want
        print(f"{'よし' if ok else 'だめ'}: {p} 絵 {n} 枚(元 {want} 枚)")
        bad += not ok
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
