#!/usr/bin/env bash
# Ship gate: nothing is called shippable until this prints PASS.
# Steps: plugin tests -> watch tests + APK on titan -> install -> smoke on the device.
set -u

REPO="${REPO:-/c/Users/Argo/work/hail2}"
TITAN="${TITAN:-root@100.68.107.42}"
BUILD_DIR="${BUILD_DIR:-/root/hailbuild2}"
WATCH="${WATCH:-192.168.4.28:39481}"
ADB="${ADB:-/c/Users/Argo/work/platform-tools/adb.exe}"
PY="${PY:-$REPO/.venv-review/Scripts/python.exe}"

fail() { echo "FAIL: $*"; exit 1; }

echo "== 1/4 plugin tests"
cd "$REPO" || fail "no repo"
result=$("$PY" -m pytest plugin -q 2>&1 | tail -3)
echo "$result" | grep -q " failed" && fail "plugin tests: $result"
echo "$result" | grep -qE "[0-9]+ passed" || fail "plugin tests: $result"
echo "   ok"

echo "== 2/4 watch tests + APK (titan)"
out=$(ssh "$TITAN" "export ANDROID_HOME=/opt/android-sdk JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 && cd $BUILD_DIR/wear && ./gradlew testDebugUnitTest assembleDebug 2>&1 | tail -5")
echo "$out" | grep -q "BUILD SUCCESSFUL" || fail "watch build: $out"
echo "   ok"

echo "== 3/4 install on the watch"
"$ADB" -s "$WATCH" shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1
scp -q "$TITAN:$BUILD_DIR/wear/app/build/outputs/apk/debug/app-debug.apk" /c/Users/Argo/work/hail-wear-candidate.apk || fail "apk copy"
"$ADB" -s "$WATCH" install -r -d /c/Users/Argo/work/hail-wear-candidate.apk 2>&1 | grep -q Success || fail "install"
echo "   ok"

echo "== 4/4 smoke on the device"
cd /c/Users/Argo || fail "no home"
hermes hail devices 2>&1 | grep -q "connected" || fail "device not connected"
hermes hail say "Ship check" >/dev/null 2>&1 || fail "say"
hermes hail notify "Ship check" "link ok" 2>&1 | grep -q '"delivered": true' || fail "notify"
echo "   ok"

echo "PASS"
