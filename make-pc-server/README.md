# Make-PC Server

Windows 클라이언트용 Make-PC 서버 애플리케이션입니다.

## 기능

- 사용자 인증 및 관리
- PC 사용 로그 기록
- 사용 시간 추적
- 세션 관리
- 관리자 웹 패널
- 학생용 웹 대시보드

## 빠른 시작

### 로컬 실행

```bash
# 의존성 설치
pip install -r requirements.txt

# 서버 실행
python run.py
```

### GCP 배포

자세한 배포 가이드는 [README_DEPLOY.md](README_DEPLOY.md)를 참조하세요.

## 주요 파일

- `main.py` - FastAPI 애플리케이션 메인
- `models.py` - 데이터베이스 모델
- `database.py` - 데이터베이스 설정
- `run.py` - 서버 실행 스크립트
- `requirements.txt` - Python 패키지 의존성

## 환경 변수

`env.example` 파일을 참조하여 `.env` 파일을 생성하세요.

## 라이선스

이 프로젝트는 개인 사용 목적으로 제작되었습니다.

