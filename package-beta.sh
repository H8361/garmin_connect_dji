#!/bin/bash
# ============================================================================
# package-beta.sh — Build the Connect IQ BETA submission package (.iq)
#
# Garmin beta apps MUST use a different app id ("alternate app id") from the
# production app. This script temporarily swaps the manifest id to the beta
# id, builds the .iq, and ALWAYS restores the production manifest afterwards
# (via an EXIT trap, even if the build fails).
#
# Usage:   ./package-beta.sh
# Output:  bin/DJI-AutoRec-beta.iq   (upload with "Beta App" checked)
#
# The beta id below was generated once with `uuid4` and must stay FIXED:
# re-uploading a beta with a changed id creates a separate listing.
# ============================================================================
set -e
cd "$(dirname "$0")"

BETA_ID="c06540c0-f947-4f96-a248-8ec8c9c7a73a"
PROD_ID="8f3a5c21-6d47-4e9b-b2a8-1c5f0d9e7a31"
MF="datafield/manifest.xml"

BAK=$(mktemp)
cp "$MF" "$BAK"
restore() { cp "$BAK" "$MF"; rm -f "$BAK"; }
trap restore EXIT

python - "$MF" "$PROD_ID" "$BETA_ID" <<'PY'
import sys
p, old, new = sys.argv[1:4]
s = open(p, encoding="utf-8").read()
if old not in s:
    raise SystemExit("ERROR: production app id not found in manifest")
open(p, "w", encoding="utf-8").write(s.replace(old, new))
PY

SDK="${SDK:-./sdk}"
JDK_DIR=$(ls -d ./jdk/jdk-* 2>/dev/null | head -1)
if [ -n "$JDK_DIR" ]; then
    export PATH="$JDK_DIR/bin:$PATH"
fi

KEY=developer_key.der
if [ ! -f "$KEY" ] && [ -f developer_key.pem ]; then
    echo "== 转换 PEM -> PKCS#8 DER =="
    openssl pkcs8 -topk8 -inform PEM -outform DER -nocrypt \
        -in developer_key.pem -out "$KEY"
fi

MC="$SDK/bin/monkeyc"
[ -x "$MC" ] || MC="$SDK/bin/monkeyc.bat"

mkdir -p bin
echo "== 构建 BETA 上架包: bin/DJI-AutoRec-beta.iq =="
echo "   beta app id = $BETA_ID"
"$MC" -f datafield/monkey.jungle -e -r -y "$KEY" -w \
    -o bin/DJI-AutoRec-beta.iq

echo ""
echo "== BETA PACKAGE OK =="
ls -la bin/DJI-AutoRec-beta.iq
echo "下一步: 上传到 Connect IQ Developer Portal 时勾选 \"Beta App\"。"
echo "正式版仍用 bin/DJI-AutoRec.iq (id=$PROD_ID), 不勾 Beta App。"
