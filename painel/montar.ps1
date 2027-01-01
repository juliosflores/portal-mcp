param([string]$Ferramentas = $env:FERRAMENTAS_ANDROID)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if (!$Ferramentas) { throw 'Informe a pasta com jdk, bt e pl.' }
$j=(Get-ChildItem "$Ferramentas/jdk/*/bin/javac.exe" | Select-Object -First 1).DirectoryName
$b=(Get-ChildItem "$Ferramentas/bt/*/aapt2.exe" | Select-Object -First 1).DirectoryName
$p=(Get-ChildItem "$Ferramentas/pl/*/android.jar" | Select-Object -First 1).FullName
$o="$PSScriptRoot/saida"
if (Test-Path "$o/c") { Remove-Item -Recurse -Force "$o/c" }
New-Item -ItemType Directory -Force "$o/c", "$o/r" | Out-Null
& "$b/aapt2.exe" compile --dir "$PSScriptRoot/res" -o "$o/res.zip"
& "$b/aapt2.exe" link -I $p --manifest "$PSScriptRoot/AndroidManifest.xml" --java "$o/r" -o "$o/u.apk" "$o/res.zip"
& "$j/javac.exe" -encoding UTF-8 --release 11 -cp $p -d "$o/c" (Get-ChildItem "$PSScriptRoot/src/*.java").FullName (Get-ChildItem "$o/r" -Filter R.java -Recurse).FullName
& "$j/java.exe" -cp "$b/lib/d8.jar" com.android.tools.r8.D8 --lib $p --min-api 33 --output $o (Get-ChildItem "$o/c" -Filter *.class -Recurse).FullName
& "$j/jar.exe" uf "$o/u.apk" -C $o classes.dex -C $PSScriptRoot idiomas
& "$b/zipalign.exe" -f 4 "$o/u.apk" "$o/a.apk"
$k="$o/painel-debug.keystore"
if (!(Test-Path $k)) {
    & "$j/keytool.exe" -genkeypair -keystore $k -storepass android -keypass android -alias painel -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=Portal MCP local'
}
& "$j/java.exe" -jar "$b/lib/apksigner.jar" sign --ks $k --ks-pass pass:android --out "$o/Portal-MCP.apk" "$o/a.apk"
& "$j/java.exe" -jar "$b/lib/apksigner.jar" verify --verbose "$o/Portal-MCP.apk"
