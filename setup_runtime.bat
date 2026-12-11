@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
if not exist "..\runtime" mkdir "..\runtime" || exit /b 1
set "UV_CACHE_DIR=%~dp0..\runtime\uv-cache"
set "UV_PYTHON_INSTALL_DIR=%~dp0..\runtime\python"
set "UV=%~dp0..\runtime\uv-0.11.8.data\scripts\uv.exe"
if exist "%UV%" goto python
curl.exe -fLsS --retry 3 -o "..\runtime\uv.whl" "https://files.pythonhosted.org/packages/f9/9b/a91a9c60dcae0e1e3da06377d38f32118a523697d461fe41bc9f117ecf59/uv-0.11.8-py3-none-win_amd64.whl" || exit /b 1
certutil -hashfile "..\runtime\uv.whl" SHA256 | findstr /i /c:"306c624c68d95dd7ea3647675323d72c1abc25f91c3e92ae4cd6f0f11b508726" >nul || exit /b 1
tar.exe -xf "..\runtime\uv.whl" -C "..\runtime" "uv-0.11.8.data/scripts/uv.exe" || exit /b 1
:python
if not exist ".venv\Scripts\python.exe" (
    "%UV%" venv --managed-python --python 3.12 ".venv" || exit /b 1
)
"%UV%" pip install --python ".venv\Scripts\python.exe" torch==2.10.0+cu130 torchvision==0.25.0+cu130 --index-url https://download.pytorch.org/whl/cu130 || exit /b 1
"%UV%" pip install --python ".venv\Scripts\python.exe" -r requirements.txt -r engine\requirements.txt || exit /b 1
".venv\Scripts\python.exe" -c "import gradio,torch,websocket; from workflow import graph; import models"
exit /b %errorlevel%

