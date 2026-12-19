#!/bin/bash
# ============================================================================
# package.sh — Build the Connect IQ Store submission package (.iq)
#
# Unlike build.sh (one device-specific PRG for sideloading), this uses
# monkeyc -e (--package-app) to compile ALL devices declared in
# datafield/manifest.xml into a single .iq application bundle for the
# Connect IQ Store.
#
# Usage:   ./package.sh
# Output:  bin/DJI-AutoRec.iq   (upload this to the Connect IQ Store)
#
# IMPORTANT: The private key (developer_key.der) must belong to the SAME
# Garmin developer account you submit with, or the store rejects the build.
# ============================================================================
set -e
cd "$(dirname "$0")"

SDK="${SDK:-./sdk}"

JDK_DIR=$(ls -d ./jdk/jdk-* 2>/dev/null | head -1)
if [ -n "$JDK_DIR" ]; then
    export PATH="$JDK_DIR/bin:$PATH"
fi

KEY=developer_key.der
if [ ! -f "$KEY" ] && [ -f developer_key.pem ]; then
    echo "== 转换 PEM -> PKCS#8 DER (monkeyc 只认 DER) =="
    openssl pkcs8 -topk8 -inform PEM -outform DER -nocrypt \
        -in developer_key.pem -out "$KEY"
fi

MC="$SDK/bin/monkeyc"
[ -x "$MC" ] || MC="$SDK/bin/monkeyc.bat"

OUT=bin
mkdir -p "$OUT"

echo "== 构建商店上架包: $OUT/DJI-AutoRec.iq =="
echo "   (按 manifest 编译所有设备, release 构建)"
"$MC" -f datafield/monkey.jungle -e -r -y "$KEY" -w -o "$OUT/DJI-AutoRec.iq"

echo ""
echo "== PACKAGE OK =="
ls -la "$OUT"/*.iq
echo "下一步: 把 bin/DJI-AutoRec.iq 上传到 Connect IQ Developer Portal。"
