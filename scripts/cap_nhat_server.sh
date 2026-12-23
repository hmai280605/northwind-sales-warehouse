#!/usr/bin/env bash
# Đưa code mới nhất từ nhánh main lên máy chủ (máy đang chạy Docker cho cả nhóm).
# Chạy sau khi Pull Request đã merge:  bash scripts/cap_nhat_server.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [ "$(git branch --show-current)" != "main" ]; then
    echo "Đang không ở nhánh main. Chạy: git switch main"; exit 1
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "Còn file đang sửa dở, hãy commit hoặc bỏ thay đổi trước."; exit 1
fi

before=$(git rev-parse HEAD)
git pull --ff-only
if [ "$before" = "$(git rev-parse HEAD)" ]; then
    echo "Máy chủ đã ở bản mới nhất, không cần cập nhật."; exit 0
fi

docker compose up -d --build
# Nạp lại các file gắn vào container (profiles.yml, dlt_pipeline.py).
docker compose restart airflow-scheduler
echo "Đã cập nhật lên $(git log -1 --format='%h %s')"
echo "Đợi 1-2 phút rồi chạy DAG load_raw_data để kiểm tra."
