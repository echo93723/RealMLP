@echo off
rem 连续编译两遍：第一遍生成 .aux 与书签，第二遍解析交叉引用与页码
cd /d "%~dp0"
xelatex -interaction=nonstopmode -halt-on-error main.tex || exit /b 1
xelatex -interaction=nonstopmode -halt-on-error main.tex || exit /b 1
echo.
echo done: main.pdf
