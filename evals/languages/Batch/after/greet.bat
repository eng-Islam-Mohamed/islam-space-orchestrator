@echo off
rem Says hello to the name in %1, or to the world when there is no name.
if "%1"=="" (
  echo Hello world
) else (
  echo Hello %1
)
