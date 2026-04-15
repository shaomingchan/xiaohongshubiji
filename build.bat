@echo off
REM RedInk Windows 一键构建脚本
echo ========================================
echo    RedInk 红墨 - Windows 打包脚本
echo ========================================
echo.

REM 检查环境
where pyinstaller >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [错误] 未找到 PyInstaller，请先安装: pip install pyinstaller
    pause
    exit /b 1
)

where pnpm >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [错误] 未找到 pnpm，请先安装 pnpm
    pause
    exit /b 1
)

REM 步骤1: 构建前端
echo [1/3] 正在构建前端...
cd frontend
call pnpm install
call pnpm build
if %ERRORLEVEL% NEQ 0 (
    echo [错误] 前端构建失败！
    pause
    exit /b 1
)
cd ..
echo [✓] 前端构建完成
echo.

REM 步骤2: PyInstaller 打包
echo [2/3] 正在使用 PyInstaller 打包...
pyinstaller build_windows.spec -y
if %ERRORLEVEL% NEQ 0 (
    echo [错误] PyInstaller 打包失败！
    pause
    exit /b 1
)
echo [✓] PyInstaller 打包完成，输出到 dist/RedInk.exe
echo.

REM 步骤3: 提示 Inno Setup 编译
echo [3/3] PyInstaller 打包完成！
echo.
echo 现在请使用 Inno Setup 编译安装脚本：
echo    installer\redink_setup.iss
echo.
echo 编译后生成的安装程序在 installer\output\RedInk-Setup-xxx.exe
echo.

echo ========================================
echo          打包流程执行完毕！
echo ========================================
echo.

pause
