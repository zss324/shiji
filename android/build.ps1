param(
 [string]$JdkBin='C:\Program Files\Java\jdk1.8.0_181\bin',
 [string]$BuildTools='D:\Codex\tools\android\sdk\build-tools\android-11',
 [string]$AaptTools='D:\Codex\tools\android\sdk\build-tools\35.0.1-download\android-15',
 [string]$AndroidJar='D:\Codex\tools\android\sdk\platforms\android-35\android.jar',
 [string]$DesugarJar='D:\Codex\tools\android\sdk\platform30\android-11\android.jar',
 [string]$ZxingJar='D:\Codex\tools\android\zxing-core-3.5.3.jar',
 [string]$OutputDir=(Join-Path $PSScriptRoot '..\dist')
)
$ErrorActionPreference='Stop'
$project=$PSScriptRoot
$build=Join-Path $project 'build'
$jdk=$JdkBin; $bt=$BuildTools; $newBt=$AaptTools; $jar=$AndroidJar
New-Item -ItemType Directory -Force -Path $build,$OutputDir | Out-Null
$env:TEMP=$build; $env:TMP=$build
function Run([string]$exe,[string[]]$arguments){ & $exe @arguments; if($LASTEXITCODE -ne 0){throw "命令失败：$exe"} }
foreach($dir in @('gen','classes','dex')){New-Item -ItemType Directory -Path (Join-Path $build $dir) -Force | Out-Null}
Run "$newBt\aapt2.exe" @('compile','--dir',"$project\res",'-o',"$build\compiled.zip")
Run "$newBt\aapt2.exe" @('link','-o',"$build\unsigned.apk",'--manifest',"$project\AndroidManifest.xml",'-I',$jar,'--java',"$build\gen","$build\compiled.zip")
$sources=@(Get-ChildItem -Path "$project\src","$build\gen" -Recurse -Filter '*.java' | ForEach-Object FullName)
Run "$jdk\javac.exe" (@('-encoding','UTF-8','-source','8','-target','8','-bootclasspath',"$bt\core-lambda-stubs.jar;$jar",'-classpath',$ZxingJar,'-d',"$build\classes")+$sources)
$classes=@(Get-ChildItem -Path "$build\classes" -Recurse -Filter '*.class' | ForEach-Object FullName)
Run "$jdk\java.exe" (@('-cp',"$bt\lib\d8.jar",'com.android.tools.r8.D8','--min-api','26','--lib',$DesugarJar,'--output',"$build\dex")+$classes+@($ZxingJar))
Push-Location "$build\dex"
try{Run "$jdk\jar.exe" @('uf',"$build\unsigned.apk",'classes.dex')}finally{Pop-Location}
Run "$bt\zipalign.exe" @('-f','4',"$build\unsigned.apk","$build\aligned.apk")
if(!(Test-Path -LiteralPath "$build\dev.keystore")){Run "$jdk\keytool.exe" @('-genkeypair','-keystore',"$build\dev.keystore",'-storepass','android','-keypass','android','-alias','shiji-dev','-dname','CN=Shiji local prototype','-keyalg','RSA','-validity','10000')}
$out=Join-Path $OutputDir 'shiji-debug.apk'
Run "$jdk\java.exe" @('-jar',"$bt\lib\apksigner.jar",'sign','--ks',"$build\dev.keystore",'--ks-pass','pass:android','--out',$out,"$build\aligned.apk")
Run "$jdk\java.exe" @('-jar',"$bt\lib\apksigner.jar",'verify','--verbose',$out)
Get-FileHash -LiteralPath $out -Algorithm SHA256
