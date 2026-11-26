@echo off
rem Builds "Onset Review.exe" on any Windows 10/11 PC and packs it as
rem Onset-Review-windows.zip next to this file. About 15-25 minutes, needs
rem internet once. Needs Python 3.12 from python.org (tick "Add python.exe to PATH").
rem Run it from the onset-hfo folder:  packaging\desktop\build_windows.bat
setlocal
cd /d "%~dp0\..\.."
where py >nul 2>nul && (set PY=py -3.12) || (set PY=python)
%PY% -m venv .build-venv || goto :fail
call .build-venv\Scripts\activate.bat
python -m pip install -q --upgrade pip
echo == Installing (about 1 GB)
python -m pip install -q ".[review]" edfio "pyinstaller==6.16.0" || goto :fail
echo == Building
python -m PyInstaller packaging\desktop\onset-review.spec --noconfirm --clean --log-level WARN || goto :fail
echo == Self-test
set ONSET_HFO_HOME=%TEMP%\onset-selftest
mkdir "%ONSET_HFO_HOME%" 2>nul
start /wait "" "dist\Onset Review\Onset Review.exe" --self-test "%ONSET_HFO_HOME%\shot.png"
if not exist "%ONSET_HFO_HOME%\shot.png" (echo Self-test FAILED, see %ONSET_HFO_HOME%\onset-review.log & goto :fail)
copy /y packaging\desktop\README-researchers.md "dist\Onset Review\README.md" >nul
copy /y LICENSE "dist\Onset Review\LICENSE.txt" >nul
powershell -NoProfile -Command "Compress-Archive -Force -Path 'dist\Onset Review' -DestinationPath 'Onset-Review-windows.zip'"
echo.
echo Done: %CD%\Onset-Review-windows.zip
pause
exit /b 0
:fail
echo Build failed.
pause
exit /b 1
