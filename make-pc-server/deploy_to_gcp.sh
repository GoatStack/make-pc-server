#!/bin/bash
# GCP 배포용 파일 업로드 스크립트
# 사용법: ./deploy_to_gcp.sh [GCP_서버_주소]
# 예: ./deploy_to_gcp.sh username@34.123.45.67

if [ -z "$1" ]; then
    echo "사용법: $0 [GCP_서버_주소]"
    echo "예: $0 username@34.123.45.67"
    exit 1
fi

GCP_SERVER=$1
REMOTE_DIR="/opt/makepc-server"

echo "=== GCP 서버에 파일 업로드 중 ==="
echo "서버: $GCP_SERVER"
echo "대상 디렉토리: $REMOTE_DIR"
echo ""

# 원격 디렉토리 생성
echo "원격 디렉토리 생성 중..."
ssh $GCP_SERVER "sudo mkdir -p $REMOTE_DIR && sudo chown -R \$USER:\$USER $REMOTE_DIR"

# 필요한 파일만 업로드 (제외: __pycache__, *.log, *.db, venv, .env)
echo "파일 업로드 중..."
rsync -avz --progress \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude '*.log' \
    --exclude '*.db' \
    --exclude '*.db-journal' \
    --exclude 'venv/' \
    --exclude '.venv/' \
    --exclude '.env' \
    --exclude 'db/' \
    --exclude '.git/' \
    --exclude '.vscode/' \
    --exclude '.idea/' \
    --exclude '*.swp' \
    --exclude '*.swo' \
    --exclude '.DS_Store' \
    --exclude 'Thumbs.db' \
    ./ $GCP_SERVER:$REMOTE_DIR/

echo ""
echo "=== 업로드 완료 ==="
echo ""
echo "다음 단계:"
echo "1. SSH 접속: ssh $GCP_SERVER"
echo "2. cd $REMOTE_DIR"
echo "3. ./install.sh 실행"
echo "4. ./start.sh 실행"


