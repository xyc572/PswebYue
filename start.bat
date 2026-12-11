@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "ROOT=%~dp0"
set "ENGINE_PORT=18087"
set "WEB_PORT=8765"

echo === PswebYue Lab (standalone) ===
echo Engine : %ROOT%engine\yue-server.exe
echo Models : %ROOT%models\
echo Adapters: %ROOT%adapters\
echo Frontend: http://127.0.0.1:%WEB_PORT%
echo.

rem CUDA13 backend needs the FULL DLL path (not "cuda13"); falls back to Vulkan if missing
if exist "%ROOT%engine\cuda13\ggml-cuda.dll" (
  set "YUE_CUDA_BACKEND=%ROOT%engine\cuda13\ggml-cuda.dll"
  set "CUDA_MSG=%ROOT%engine\cuda13\ggml-cuda.dll"
) else (
  set "YUE_CUDA_BACKEND="
  set "CUDA_MSG=cuda13 DLL missing, engine falls back to Vulkan"
)
echo CUDA   : %CUDA_MSG%
echo.

netstat -ano | findstr /c:"127.0.0.1:%ENGINE_PORT%" | findstr /c:"LISTENING" >nul
if errorlevel 1 (
  echo [1/2] Starting engine on port %ENGINE_PORT% ...
  start "PswebYue Engine" /D "%ROOT%engine" "%ROOT%engine\yue-server.exe" --model "%ROOT%models\YuE2-3B-Q8_0.gguf" --vae "%ROOT%models\YuE2-Vae-F32.gguf" --companion "%ROOT%models\nar_lora_joint_v9.safetensors" --adapters "%ROOT%adapters" --host 127.0.0.1 --port %ENGINE_PORT%
  echo Waiting ~12s for engine self-test ...
  ping -n 13 127.0.0.1 >nul
) else (
  echo [1/2] Engine already listening on %ENGINE_PORT%, skip.
)

rem 避免重复实例：Windows SO_REUSEADDR 会让两个 python 同时 LISTEN 同一端口，请求随机分流
netstat -ano | findstr /c:"127.0.0.1:%WEB_PORT%" | findstr /c:"LISTENING" >nul
if not errorlevel 1 (
  echo [!] Frontend already listening on %WEB_PORT%. Close the existing window first,
  echo     or just open http://127.0.0.1:%WEB_PORT% directly.
  pause
  exit /b 0
)

echo [2/2] Starting frontend on http://127.0.0.1:%WEB_PORT%
python "%ROOT%app\server.py" --engine-port %ENGINE_PORT% --port %WEB_PORT% %*
pause
