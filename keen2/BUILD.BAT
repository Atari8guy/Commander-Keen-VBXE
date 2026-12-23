@echo off
rem Build KEEN2.ATR, KEEN2.CAR and KEEN2.BIN into keen2\build\
rem Usage: BUILD <Keen 2 v1.31 folder or zip>
python "%~dp0tools\build.py" %*
