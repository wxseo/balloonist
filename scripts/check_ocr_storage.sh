#!/usr/bin/env bash
# Run from the extracted rescue bundle as root on the Docker host.
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c SHA256SUMS
db=/www/wwwroot/bubble.biqs.cn/data/jobs.sqlite3
docker inspect drawing-ocr --format 'running={{.State.Running}} project={{index .Config.Labels "com.docker.compose.project"}} service={{index .Config.Labels "com.docker.compose.service"}}'
test "$(docker inspect drawing-ocr --format '{{.State.Running}}')" = false
test "$(docker inspect drawing-ocr --format '{{range .Mounts}}{{if eq .Destination "/app/data"}}{{.Source}}{{end}}{{end}}')" = "$(dirname "$db")"
docker compose version || echo "CHECK compose version"
free -h
df -h "$db"
python3 -c 'import sys,sqlite3;print(sys.version.split()[0], sqlite3.sqlite_version)'
python3 scripts/compact_jobs.py "$db"
while read -r expected file; do
    actual=$(docker cp "drawing-ocr:/app/$file" - | tar -xOf - | sha256sum | cut -d' ' -f1)
    if [[ "$actual" == "$expected" ]]; then
        echo "MATCH $file"
    else
        echo "DIFF $file"
    fi
done < BASE.sha256
