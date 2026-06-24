@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================
echo   📊 关键词热度分析工具
echo   抖音 ^& 小红书
echo ==========================================
echo.

REM Check if dependencies installed
python -c "import flask" 2>nul
if %errorlevel% neq 0 (
    echo ⏳ 首次运行，正在安装依赖...
    python -m pip install -r requirements.txt -q
    echo ✅ 依赖安装完成
    echo.
)

echo 🚀 启动 Web 看板...
echo    浏览器打开 http://localhost:5000
echo    按 Ctrl+C 退出
echo.
python main.py web
pause
