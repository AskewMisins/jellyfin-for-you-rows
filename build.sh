#!/usr/bin/env bash
# Builds the plugin with Docker, so you don't have to install anything.  Result: out/for-you-rows_<version>.zip
set -euo pipefail
cd "$(dirname "$0")"
VERSION=$(sed -n 's:.*<Version>\(.*\)</Version>.*:\1:p' src/ForYouRows.csproj)
ABI=$(sed -n 's:.*<JellyfinVersion>\(.*\)</JellyfinVersion>.*:\1:p' src/ForYouRows.csproj)
GUID=$(sed -n 's:.*Guid.Parse("\(.*\)").*:\1:p' src/Plugin.cs)
CACHE=${NUGET_CACHE:-$PWD/.nuget}
mkdir -p "$CACHE" out

docker run --rm --user "$(id -u):$(id -g)" --cpus 4 --memory 2500m \
  -e HOME=/tmp -e DOTNET_CLI_TELEMETRY_OPTOUT=1 -e DOTNET_NOLOGO=1 -e NUGET_PACKAGES=/nuget \
  -v "$CACHE":/nuget -v "$PWD/src":/source:ro -v "$PWD/out":/out \
  mcr.microsoft.com/dotnet/sdk:10.0 bash -c '
    set -e
    cp -r /source /tmp/build && cd /tmp/build
    dotnet build -c Release -o /tmp/result -warnaserror
    cp /tmp/result/Jellyfin.Plugin.ForYouRows.dll /out/'

cat > out/meta.json <<M
{
  "category": "General",
  "description": "Recommendation rows from what each person watched. Nothing leaves your server.",
  "guid": "$GUID",
  "name": "For You Rows",
  "overview": "For you, Because you watched, Family night",
  "owner": "AskewMisins",
  "targetAbi": "$ABI.0",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "version": "$VERSION",
  "status": "Active",
  "autoUpdate": true
}
M
ZIP="for-you-rows_$VERSION.zip"
rm -f "out/$ZIP"
(cd out && zip -q -X "$ZIP" Jellyfin.Plugin.ForYouRows.dll meta.json)
echo "out/$ZIP"
echo "md5 for manifest.json: $(md5sum "out/$ZIP" | cut -d' ' -f1)"
