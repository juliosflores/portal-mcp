#!/bin/bash
# Monta o APK de teste. Usa as ferramentas que ja estao em ps-portal (so leitura). Saida: apk-teste/saida/portal-teste.apk
set -e
cd "$(dirname "$0")"; R=$(pwd -W); F=${FERRAMENTAS_ANDROID:-$R/../../ps-portal/ferramentas-android}
J=$(ls -d "$F"/jdk/*/ | head -1); B=$(ls -d "$F"/bt/*/ | head -1); P=$(ls "$F"/pl/*/android.jar)
O=$R/saida; mkdir -p saida/c
"${B}aapt2.exe" link -I "$P" --manifest "$R/AndroidManifest.xml" -o "$O/u.apk"
"${J}bin/javac.exe" -encoding UTF-8 -nowarn --release 11 -cp "$P" -d "$O/c" "$R"/src/*.java
"${J}bin/java.exe" -cp "${B}lib/d8.jar" com.android.tools.r8.D8 --lib "$P" --min-api 33 --output "$O" "$O"/c/org/portalmcp/teste/*.class
python -I -c "import zipfile,sys;zipfile.ZipFile(sys.argv[1],'a',zipfile.ZIP_DEFLATED).write(sys.argv[2],'classes.dex')" "$O/u.apk" "$O/classes.dex"
"${B}zipalign.exe" -f 4 "$O/u.apk" "$O/a.apk"
# Chave propria, so deste teste. NUNCA a chave do Launcher.
K=$O/chave-teste.keystore
[ -f "$K" ] || "${J}bin/keytool.exe" -genkeypair -keystore "$K" -storepass android -keypass android -alias teste -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=portal-mcp teste"
"${J}bin/java.exe" -jar "${B}lib/apksigner.jar" sign --ks "$K" --ks-pass pass:android --out "$O/portal-teste.apk" "$O/a.apk"
"${J}bin/java.exe" -jar "${B}lib/apksigner.jar" verify "$O/portal-teste.apk" && echo ASSINATURA_OK
ls -l "$O/portal-teste.apk"
