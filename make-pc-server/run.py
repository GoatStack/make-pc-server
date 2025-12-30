"""
서버 실행 스크립트
외부 접속을 위해 0.0.0.0으로 바인딩
"""
import uvicorn
import os
import sys
from pathlib import Path

# 현재 디렉토리를 Python path에 추가
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

if __name__ == "__main__":
    # 환경 변수에서 포트와 호스트 가져오기 (기본값: 8000, 0.0.0.0)
    host = os.environ.get("MAKEPC_HOST", "0.0.0.0")
    port = int(os.environ.get("MAKEPC_PORT", "8000"))
    
    # 프로덕션 모드 설정
    reload = os.environ.get("MAKEPC_RELOAD", "false").lower() == "true"
    
    print(f"서버 시작: http://{host}:{port}")
    print(f"외부 접속 가능: http://<서버IP>:{port}")
    
    # main 모듈을 직접 import하여 app 가져오기
    import main
    app = main.app
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )

