#!/bin/bash
# Make-PC 서버 설치 스크립트 (Linux)

set -e

echo "=== Make-PC 서버 설치 시작 ==="

# Python 확인
if ! command -v python3 &> /dev/null; then
    echo "Python3가 설치되어 있지 않습니다. 설치 중..."
    sudo apt update
    sudo apt install -y python3 python3-pip python3-venv
fi

# 가상환경 생성
if [ ! -d "venv" ]; then
    echo "가상환경 생성 중..."
    python3 -m venv venv
fi

# 가상환경 활성화
echo "가상환경 활성화 중..."
source venv/bin/activate

# pip 업그레이드
echo "pip 업그레이드 중..."
pip install --upgrade pip

# 의존성 설치
echo "의존성 설치 중..."
pip install -r requirements.txt

# 환경 변수 파일 생성 (없는 경우)
if [ ! -f ".env" ]; then
    echo "환경 변수 파일 생성 중..."
    cp env.example .env
    echo "⚠️  .env 파일을 확인하고 필요한 값들을 수정하세요!"
fi

# 실행 권한 부여
chmod +x start.sh
chmod +x run.py

echo ""
echo "=== 설치 완료 ==="
echo ""
echo "서버 실행 방법:"
echo "  1. 수동 실행: ./start.sh"
echo "  2. 또는: source venv/bin/activate && python run.py"
echo ""
echo "외부 접속을 위해 방화벽 설정을 확인하세요!"
echo "자세한 내용은 README_DEPLOY.md를 참조하세요."


