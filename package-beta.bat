@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

REM ===========================================================================
REM package-beta.bat - Build the Connect IQ BETA submission package (.iq)
REM
REM Beta apps must use a different app id ("alternate app id"). This script
REM temporarily swaps the manifest id, builds the .iq, then restores the
REM production manifest. Run this from a normal (non-embedded) terminal.
REM
REM Output: bin\DJI-AutoRec-beta.iq   (upload with "Beta App" checked)
REM ===========================================================================

set BETA_ID=c06540c0-f947-4f96-a248-8ec8c9c7a73a
set PROD_ID=8f3a5c21-6d47-4e9b-b2a8-1c5f0d9e7a31
set MF=datafield\manifest.xml
set BAK=datafield\manifest.beta.bak

REM backup production manifest
copy /Y "%MF%" "%BAK%" >nul

REM swap in beta id
python -c "import sys; p,o,n=sys.argv[1:4]; s=open(p,encoding='utf-8').read(); assert o in s, 'prod id not found'; open(p,'w',encoding='utf-8').write(s.replace(o,n))" "%MF%" "%PROD_ID%" "%BETA_ID%"
if errorlevel 1 goto restore_fail

set JDK_DIR=
for /d %%D in (jdk\jdk-*) do set JDK_DIR=%%D
if defined JDK_DIR set PATH=%JDK_DIR%\bin;%PATH%

set KEY=developer_key.der
if not exist "%KEY%" if exist developer_key.pem (
  openssl pkcs8 -topk8 -inform PEM -outform DER -nocrypt -in developer_key.pem -out "%KEY%"
)

if not exist bin mkdir bin
echo == Building BETA package: bin\DJI-AutoRec-beta.iq ==
echo    beta app id = %BETA_ID%
java -Dfile.encoding=UTF-8 -cp sdk\bin\monkeybrains.jar com.garmin.monkeybrains.Monkeybrains -f datafield\monkey.jungle -e -r -y "%KEY%" -w -o bin\DJI-AutoRec-beta.iq
set BUILD_RC=%errorlevel%

REM restore production manifest
copy /Y "%BAK%" "%MF%" >nul
del "%BAK%" >nul 2>&1

if not "%BUILD_RC%"=="0" (
  echo == BUILD FAILED (rc=%BUILD_RC%) - manifest restored ==
  exit /b %BUILD_RC%
)

echo.
echo == BETA PACKAGE OK ==
dir bin\DJI-AutoRec-beta.iq
echo Upload to Connect IQ Developer Portal with "Beta App" checked.
echo Production app stays at bin\DJI-AutoRec.iq (id=%PROD_ID%), no Beta checkbox.
exit /b 0

:restore_fail
echo ERROR: could not swap beta id; manifest unchanged.
if exist "%BAK%" (copy /Y "%BAK%" "%MF%" >nul & del "%BAK%" >nul 2>&1)
exit /b 1
