#!/usr/bin/env bash
set -euo pipefail
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
sdk="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
tools="${BUILD_TOOLS_DIR:-${sdk}/build-tools/35.0.1}"
platform="${ANDROID_JAR:-${sdk}/platforms/android-35/android.jar}"
out="${1:-${project}/build/GPU-Duel-online-offline.apk}"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
src="$project/app/src/main"
mkdir -p "$work/classes" "$work/dex" "$(dirname -- "$out")"
javac --release 8 -cp "$platform" -d "$work/classes" "$src/java/pe/gpuduelo/MainActivity.java"
(cd "$work/classes" && zip -qr "$work/classes.jar" .)
"$tools/d8" --min-api 29 --lib "$platform" --output "$work/dex" "$work/classes.jar"
"$tools/aapt" package -f -M "$src/AndroidManifest.xml" -I "$platform" -S "$src/res" -A "$src/assets" -F "$work/raw.apk"
(cd "$work/dex" && zip -q "$work/raw.apk" classes.dex)
"$tools/zipalign" -f -p 4 "$work/raw.apk" "$work/aligned.apk"
keystore="${GPU_KEYSTORE:-${project}/build/gpu-duelo-debug.jks}"
alias="${GPU_KEY_ALIAS:-gpuduelo}"
export GPU_KEYSTORE_PASS="${GPU_KEYSTORE_PASS:-android}"
if [[ ! -f "$keystore" ]]; then
  mkdir -p "$(dirname -- "$keystore")"
  keytool -genkeypair -keystore "$keystore" -storepass:env GPU_KEYSTORE_PASS -keypass:env GPU_KEYSTORE_PASS \
    -alias "$alias" -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=GPU Duel, O=GPU Duel, C=PE'
fi
"$tools/apksigner" sign --v4-signing-enabled false --ks "$keystore" --ks-key-alias "$alias" \
  --ks-pass env:GPU_KEYSTORE_PASS --key-pass env:GPU_KEYSTORE_PASS --out "$out" "$work/aligned.apk"
"$tools/apksigner" verify --verbose "$out"
