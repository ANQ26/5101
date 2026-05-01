@echo off
echo Starting Java Backend Service...

cd /d "%~dp0java-backend"

echo Building project...
mvn clean compile

echo Starting Spring Boot application...
mvn spring-boot:run

pause
