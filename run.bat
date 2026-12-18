@echo off
rem Mo trang on tap KTCT. May chu chay ngam (khong hien cua so),
rem tu tat khi ban dong het tab trinh duyet.
cd /d "%~dp0" || exit /b 1
if not exist "web\index.html" (echo Khong tim thay thu muc web canh run.bat & pause & exit /b 1)

where pythonw >nul 2>nul && (start "" pythonw "%~dp0serve.py" & exit /b 0)
where pyw >nul 2>nul && (start "" pyw "%~dp0serve.py" & exit /b 0)
where python >nul 2>nul && (start "" /min python "%~dp0serve.py" & exit /b 0)
where py >nul 2>nul && (start "" /min py "%~dp0serve.py" & exit /b 0)

echo Khong co Python - mo truc tiep file index.html.
start "" "%~dp0web\index.html"
exit /b 0
