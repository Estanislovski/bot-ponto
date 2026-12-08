@echo off
chcp 65001 >nul
title Bot do Ponto - Instalação
cd /d "%~dp0"
echo ============================================
echo  Bot do Ponto - Instalação
echo  Desenvolvido por Raphaella Cangane
echo ============================================
where python >nul 2>nul || (echo Python não encontrado. Instale o Python 3.11 ou mais novo em python.org, marcando "Add Python to PATH". & pause & exit /b 1)
echo.
if not exist config.ini (copy /y config.exemplo.ini config.ini >nul & echo config.ini criado a partir do config.exemplo.ini.)
echo [1/4] Instalando bibliotecas...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || (echo Erro ao instalar bibliotecas. & pause & exit /b 1)
echo.
echo [2/4] Instalando o navegador do bot...
python -m playwright install chromium || (echo Erro ao instalar o navegador. & pause & exit /b 1)
echo.
echo [3/4] Configurando usuário e senha (janela vai abrir)...
python bot_ponto.py --configurar
echo.
echo [4/4] Agendando para dias úteis às 17:30...
for /f "delims=" %%i in ('where pythonw') do (set "PYW=%%i" & goto :achou)
:achou
schtasks /Create /TN "Bot do Ponto" /TR "\"%PYW%\" \"%~dp0bot_ponto.py\"" /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 17:30 /F
echo.
echo Instalação concluída. O bot está em modo SIMULAÇÃO (config.ini).
echo Depois de conferir as simulações, troque "modo = simulacao" por "modo = real".
pause
