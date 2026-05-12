@echo off
chcp 65001 >nul
echo ========================================
echo    内控管理知识库 - 启动程序
echo ========================================
echo.

cd /d "%~dp0"

:: 检查依赖
python -c "import flask" 2>nul
if %errorlevel% neq 0 (
    echo [安装] 正在安装依赖...
    pip install flask flask-cors jieba pdfplumber beautifulsoup4 lxml
)

:: 检查数据库
if not exist "data\knowledge.db" (
    echo [初始化] 正在导入法规数据...
    python import_data.py
) else (
    echo [检查] 数据库已就绪
)

:: 启动应用
echo [启动] 内控管理知识库...
echo.
echo 打开浏览器访问: http://localhost:5000
echo.
python app.py

pause
