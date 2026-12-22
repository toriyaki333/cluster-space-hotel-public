#!/bin/sh
# Unity を開かずに、Editor と tools/ci のスクリプトの名前のぶつかり・文法・型をざっと調べる(Claude の所で使う)。
# UnityStubs.cs は使っている Unity の関数の形だけを写した物。中身は無いので、動き(実行時)は調べられない。
# 要るもの: mono-mcs(apt install mono-mcs)
cd "$(dirname "$0")/../.."
# 2026-12-22 [ロイヤルBGM] 指示 20261222093300198: mono-mcs を apt で入れられない作業場(apt の取り先に届かない)で、C# を変えていない push まで止まった。
#   mcs が無い時は、main から C#(Editor・tools/ci・型の写し tools/compile-check の .cs)が変わっていない時だけ飛ばす(GitHub の selftest が mcs と Roslyn で通す)。変えていれば止める
if ! command -v mcs >/dev/null 2>&1; then
  CS=$(git diff --name-only origin/main -- 'Assets/SpaceHotel/Editor/*.cs' 'tools/ci/*.cs' 'tools/compile-check/*.cs' 2>/dev/null; git status --porcelain -- 'Assets/SpaceHotel/Editor/*.cs' 'tools/ci/*.cs' 'tools/compile-check/*.cs' 2>/dev/null)
  if git rev-parse --git-dir >/dev/null 2>&1 && git rev-parse -q --verify origin/main >/dev/null && [ -z "$CS" ]; then echo "mcs が無い・main から C# の変更なし: 飛ばした(GitHub の selftest で通す)"; exit 0; fi
  echo "mcs が無い(apt install mono-mcs)。C# を変えたので通さない: $CS"; exit 1
fi
for d in "" "-define:UNITY_POST_PROCESSING_STACK_V2"; do
  mcs -langversion:latest -target:library $d -out:/tmp/spacehotel-check.dll \
    tools/compile-check/UnityStubs.cs tools/compile-check/UnityStubs2.cs Assets/SpaceHotel/Editor/*.cs tools/ci/*.cs || exit 1
done
# 2026-12-20 指示 20261220132600127: mcs は「代入していない変数を使う」(CS0165)を見落とす。SpaceHotelCluster.cs の
#   「to != null && Stand(.., out var why)」で why を使い、mcs は通ったのに Unity(Roslyn)で止まり、予約表の回(r14)を1回むだにした。
#   dotnet がある所(GitHub の selftest)では Unity と同じ Roslyn でもう一度通す。手元に dotnet が無ければ飛ばす(その旨を出す)
if command -v dotnet >/dev/null 2>&1; then
  RD=$(mktemp -d); cp tools/compile-check/UnityStubs.cs tools/compile-check/UnityStubs2.cs Assets/SpaceHotel/Editor/*.cs tools/ci/*.cs "$RD/"
  printf '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>netstandard2.1</TargetFramework><LangVersion>9.0</LangVersion><Nullable>disable</Nullable><NoWarn>$(NoWarn);CS0108;CS0114;CS0162;CS0168;CS0169;CS0219;CS0414;CS0649;CS0618;CS8632</NoWarn><EnableDefaultCompileItems>true</EnableDefaultCompileItems><GenerateAssemblyInfo>false</GenerateAssemblyInfo></PropertyGroup></Project>' > "$RD/c.csproj"
  dotnet build "$RD/c.csproj" -nologo -v q 2>&1 | grep -E "error CS" | sort -u | head -20 > "$RD/err.txt"
  if [ -s "$RD/err.txt" ]; then cat "$RD/err.txt"; echo "Roslyn(Unity と同じ)で止まった"; exit 1; fi
  echo "Roslyn: 通った"
else
  echo "Roslyn: dotnet が無いので飛ばした(GitHub の selftest で通す)"
fi
echo "OK"
