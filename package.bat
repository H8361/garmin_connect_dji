@echo off
rem ============================================================================
rem package.bat - Build the Connect IQ Store submission package (.iq)
rem
rem Unlike build.bat (which makes one device-specific PRG for sideloading),
rem this uses monkeyc -e (--package-app) to compile ALL devices declared in
rem datafield/manifest.xml into a single .iq application bundle for the
rem Connect IQ Store. The store re-signs with YOUR developer account.
rem
rem Usage:   package.bat
rem Output:  bin\DJI-AutoRec.iq   (upload this to the Connect IQ Store)
rem
rem IMPORTANT: The private key used here (developer_key.der) must belong to
rem the SAME Garmin developer account you submit with, otherwise the store
rem rejects the build. Use a key generated from that account's developer cert.
rem ============================================================================

setlocal
set "ROOT=%~dp0"
set "SDK=%ROOT%sdk"

rem ---- bundled JDK ----
set "JDKDIR="
for /d %%D in ("%ROOT%jdk\jdk-*") do set "JDKDIR=%%D"
if defined JDKDIR set "PATH=%JDKDIR%\bin;%PATH%"

set "KEY=%ROOT%developer_key.der"
if not exist "%KEY%" (
    if exist "%ROOT%developer_key.pem" (
        echo == Converting PEM to PKCS#8 DER ==
        openssl pkcs8 -topk8 -inform PEM -outform DER -nocrypt -in "%ROOT%developer_key.pem" -out "%KEY%"
    ) else (
        echo [ERROR] developer_key.der / developer_key.pem not found in %ROOT%
        exit /b 1
    )
)

set "MC=%SDK%\bin\monkeyc.bat"
if not exist "%MC%" (
    echo [ERROR] monkeyc not found: %MC%
    exit /b 1
)

if not exist "%ROOT%bin" mkdir "%ROOT%bin"

echo == Building Store package: bin\DJI-AutoRec.iq ==
echo    (compiling all devices from manifest, release build)
call "%MC%" -f "%ROOT%datafield\monkey.jungle" -e -r -y "%KEY%" -w -o "%ROOT%bin\DJI-AutoRec.iq"
if errorlevel 1 goto :fail

echo.
echo == PACKAGE OK ==
dir /b "%ROOT%bin\*.iq"
echo Next: upload bin\DJI-AutoRec.iq in the Connect IQ Developer Portal.
exit /b 0

:fail
echo [FAILED] package build error - see messages above
exit /b 1
