@echo off
rem Build KEEN1.ATR, KEEN1.CAR and KEEN1.BIN into build3\
rem Usage: BUILD <Keen 1 v1.31 folder or zip>
python "%~dp0tools\build.py" %*
