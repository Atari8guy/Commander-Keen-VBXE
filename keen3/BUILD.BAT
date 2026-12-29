@echo off
rem Build KEEN3.ATR, KEEN3.CAR and KEEN3.BIN into keen3\build\
rem Usage: BUILD <Keen 3 v1.31 folder or zip>
python "%~dp0tools\build.py" %*
