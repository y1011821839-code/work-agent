@echo off
chcp 65001 >nul
echo ==========================================
echo   🤖 智能办公助手 Agent
echo ==========================================
echo.

cd /d "%~dp0"

echo [1] 安装依赖...
pip install -r requirements.txt -q

echo.
echo [2] 启动 Web 界面...
echo.
python -m streamlit run frontend\streamlit_app.py --server.port 8501

pause