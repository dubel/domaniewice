#!/usr/bin/env bash
# Import zombie.fbx i rece.fbx do pustego projektu Unity w build/zombie/unity_test i wypis osi, skali, klipów.
set -euo pipefail
cd "$(dirname "$0")/../.."
T=build/zombie/unity_test
mkdir -p $T/Assets/Editor $T/Packages $T/ProjectSettings
cp unity/ProjectSettings/ProjectVersion.txt $T/ProjectSettings/
echo '{"dependencies":{"com.unity.modules.animation":"1.0.0"}}' > $T/Packages/manifest.json
cp narzedzia/zombie/SprawdzImport.cs $T/Assets/Editor/
cp build/zombie/*.fbx $T/Assets/
UNITY=${UNITY:-$(ls -d ~/Unity/Hub/Editor/6000.*/Editor/Unity | sort -V | tail -1)}
CZAS=${CZAS:-600} PAMIEC=12G narzedzia/lim.sh "$UNITY" -batchmode -nographics -quit -projectPath "$PWD/$T" -logFile "$T/log.txt" -executeMethod SprawdzImport.Start || tail -20 $T/log.txt
cat $T/wynik.txt
