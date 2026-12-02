@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"
echo ============================================
echo  데드 오어 얼라이브 5 플러스 PS Vita 한글패치 v1.1
echo ============================================
echo.
echo  이 폴더에 다음 파일을 함께 두세요.
echo   - xdelta3.exe (또는 xdelta.exe)
echo   - 복호화된 원본 .lnk 7개 (ux0:app/PCSG00167/ 의 파일)
echo   - 1.01 업데이트를 설치했다면 patch_cross_play.lnk 도 (ux0:patch/PCSG00167/ 의 파일)
echo  결과는 rePatch\PCSG00167 폴더에 만들어집니다.
echo.
set "XD="
for %%X in (xdelta3.exe xdelta.exe) do if not defined XD if exist "%%X" set "XD=%CD%\%%X"
if not defined XD (echo [오류] xdelta3.exe 가 없습니다. 이 폴더에 넣어 주세요. & goto :end)
set FAIL=0
call :one common c7831a11d11a618b0d23005989263be1
call :one message ede2a6ad775b2c0a032824e542532087
call :one patch_02_catalog c3a9eb9fa75f02d3119417d57fd95853
call :one patch_02_title_update 0f363645bd20319697f91764494aba1a
call :one rtm_common 1cdbd9488eb4cca0de49fa064257c7e5
call :one sprite_common e1a1af99af9b7aae182a5af29dc89afd
call :one sprite_ingame f80e7a73bdcc7af04cf2e9212603a913
set N=7
if exist "patch_cross_play.lnk" (call :one patch_cross_play 2fa256c7fa66b0a9656ad25c3f7b3c40 & set N=8) else (echo [건너뜀] patch_cross_play.lnk 없음 - 1.00 그대로 쓰면 필요 없습니다)
echo.
if "%FAIL%"=="0" (
  echo 완료: rePatch\PCSG00167 폴더의 !N!개 파일을
  echo   - 실기: ux0:rePatch/PCSG00167/ 에 복사 ^(rePatch 플러그인 필요^)
  echo   - Vita3K: ux0/app/PCSG00167/ 의 같은 파일에 덮어쓰기
  echo 게임 옵션 - 언어 설정 - 메뉴 언어를 "한국어/일본어 음성"으로 고르세요.
) else (
  echo [실패] 위 오류를 확인하세요. 원본은 바뀌지 않았습니다.
)
:end
echo.
pause
exit /b

:one
if not exist "%1.lnk" (echo [오류] %1.lnk 가 없습니다. & set FAIL=1 & exit /b)
set "H="
for /f "skip=1 delims=" %%h in ('certutil -hashfile "%1.lnk" MD5') do if not defined H set "H=%%h"
set "H=!H: =!"
if /i not "!H!"=="%2" (echo [오류] %1.lnk MD5가 다릅니다: !H! ^(필요: %2^) & set FAIL=1 & exit /b)
if not exist "rePatch\PCSG00167" mkdir "rePatch\PCSG00167"
"%XD%" -d -f -s "%1.lnk" "%1_KR.xdelta" "rePatch\PCSG00167\%1.lnk"
if errorlevel 1 (echo [오류] %1 패치 실패 & set FAIL=1 & exit /b)
echo [완료] %1.lnk
exit /b
