#!/bin/bash
# 서버 실행 스크립트 (Linux/Mac)

# 가상환경 활성화 (있는 경우)
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# 환경 변수 설정 (필요시 수정)
export MAKEPC_HOST=${MAKEPC_HOST:-0.0.0.0}
export MAKEPC_PORT=${MAKEPC_PORT:-8000}
export MAKEPC_RELOAD=${MAKEPC_RELOAD:-false}

# 서버 실행
python run.py


