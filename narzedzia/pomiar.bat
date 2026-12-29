@echo off
rem Czas GPU w osmiu widokach bez limitu klatek, ok. 4 minut; nic innego nie moze wtedy pracowac. Wyniki: pomiar\*.json
cd /d "%~dp0"
if not exist pomiar mkdir pomiar
for %%r in (1600x900 1920x1080 2560x1440 3840x2160) do (
  echo %%r
  start "" /wait Domaniewice.exe -screen-fullscreen 0 -screen-width 640 -screen-height 360 -logFile pomiar\d3d12-%%r.log -kamery kamery_gpu.json -pomiar pomiar\d3d12-%%r.json -rozmiar %%r -skala 1
)
start "" /wait Domaniewice.exe -force-vulkan -screen-fullscreen 0 -screen-width 640 -screen-height 360 -logFile pomiar\vulkan-2560x1440.log -kamery kamery_gpu.json -pomiar pomiar\vulkan-2560x1440.json -rozmiar 2560x1440 -skala 1
type pomiar\*.json
pause
