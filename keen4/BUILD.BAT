@echo off
rem Build KEEN4.ATR, KEEN4.CAR and KEEN4.BIN into keen4\build\
rem Usage: BUILD <Keen 4 v1.4 folder or zip>
python "%~dp0tools\build.py" %*
