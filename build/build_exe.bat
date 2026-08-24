@echo off
REM Gera o executavel DetectorDuplicidades.exe (Windows 10/11 64 bits).
REM Deve ser executado a partir da raiz do projeto, com um ambiente
REM virtual Python ja criado e as dependencias de requirements.txt
REM instaladas (inclui PyInstaller).

setlocal

cd /d "%~dp0\.."

if not exist ".venv\Scripts\activate.bat" (
    echo [ERRO] Ambiente virtual nao encontrado em .venv\
    echo Crie-o primeiro com: python -m venv .venv
    echo E instale as dependencias com: .venv\Scripts\pip install -r requirements.txt
    exit /b 1
)

call ".venv\Scripts\activate.bat"

echo Limpando builds anteriores...
if exist "build\DetectorDuplicidades" rmdir /s /q "build\DetectorDuplicidades"
if exist "dist\DetectorDuplicidades.exe" del /q "dist\DetectorDuplicidades.exe"

echo Executando PyInstaller...
pyinstaller DetectorDuplicidades.spec --noconfirm

if errorlevel 1 (
    echo [ERRO] Falha ao gerar o executavel.
    exit /b 1
)

echo.
echo Build concluido: dist\DetectorDuplicidades.exe
echo Copie a pasta dist\ inteira (ou apenas o .exe) para o computador de destino.

endlocal
