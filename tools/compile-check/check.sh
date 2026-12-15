#!/bin/sh
# Unity を開かずに、Editor と tools/ci のスクリプトの名前のぶつかり・文法・型をざっと調べる(Claude の所で使う)。
# UnityStubs.cs は使っている Unity の関数の形だけを写した物。中身は無いので、動き(実行時)は調べられない。
# 要るもの: mono-mcs(apt install mono-mcs)
cd "$(dirname "$0")/../.."
for d in "" "-define:UNITY_POST_PROCESSING_STACK_V2"; do
  mcs -langversion:latest -target:library $d -out:/tmp/spacehotel-check.dll \
    tools/compile-check/UnityStubs.cs tools/compile-check/UnityStubs2.cs Assets/SpaceHotel/Editor/*.cs tools/ci/*.cs || exit 1
done
echo "OK"
