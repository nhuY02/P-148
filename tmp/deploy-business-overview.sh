#!/bin/sh
set -eu
cd /home/ubuntu/app
backup="/home/ubuntu/deploy-backups/business-overview-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$backup/source" "$backup/staged"
for file in app/api/admin_routes.py app/services/business_analytics.py frontend/src/features/admin/AdminView.tsx frontend/src/features/admin/BusinessOverview.tsx frontend/src/app/globals.css; do
  if [ -f "$file" ]; then
    mkdir -p "$backup/source/$(dirname "$file")"
    cp -p "$file" "$backup/source/$file"
  else
    printf '%s\n' "$file" >> "$backup/previously-absent.txt"
  fi
done
sudo cp -a frontend/.next "$backup/next"
tar -xzf /home/ubuntu/business-overview-deploy-20261020.tar.gz -C "$backup/staged"
for file in app/api/admin_routes.py app/services/business_analytics.py frontend/src/features/admin/AdminView.tsx frontend/src/features/admin/BusinessOverview.tsx frontend/src/app/globals.css; do
  cp "$backup/staged/$file" "$file"
done
printf 'BACKUP=%s\n' "$backup"
sudo docker compose restart backend
sudo docker exec xex-frontend sh -c 'cd /app && npm run build'
sudo docker restart xex-frontend
sudo docker compose ps backend
