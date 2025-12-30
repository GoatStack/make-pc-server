# GCP 배포 체크리스트

## 배포 전 확인사항

### ✅ 업로드할 파일 목록
- [x] `__init__.py`
- [x] `database.py`
- [x] `main.py`
- [x] `models.py`
- [x] `run.py`
- [x] `requirements.txt`
- [x] `start.sh`
- [x] `install.sh`
- [x] `makepc-server.service`
- [x] `env.example`
- [x] `templates/` 폴더 전체
- [x] `.gitignore`

### ❌ 업로드하지 않을 파일
- [ ] `__pycache__/` (자동 생성)
- [ ] `*.log` (서버에서 생성)
- [ ] `db/` (서버에서 자동 생성)
- [ ] `*.db` (서버에서 생성)
- [ ] `venv/` (서버에서 생성)
- [ ] `.env` (서버에서 생성)
- [ ] `start.bat` (Windows 전용, Linux에서는 불필요)

---

## 배포 방법

### 방법 1: rsync 사용 (권장)
```bash
# deploy_to_gcp.sh 스크립트 사용
chmod +x deploy_to_gcp.sh
./deploy_to_gcp.sh username@외부IP주소
```

### 방법 2: SCP 사용
```bash
# 필요한 파일만 수동으로 업로드
scp -r __init__.py database.py main.py models.py run.py requirements.txt start.sh install.sh makepc-server.service env.example templates/ username@외부IP주소:/opt/makepc-server/
```

### 방법 3: Git 사용 (권장)
```bash
# GCP 서버에서
cd /opt
sudo git clone <your-repo-url> makepc-server
sudo chown -R $USER:$USER makepc-server
```

---

## GCP 서버에서 실행할 명령어

```bash
# 1. 디렉토리로 이동
cd /opt/makepc-server

# 2. 설치 스크립트 실행
chmod +x install.sh
./install.sh

# 3. 환경 변수 설정
cp env.example .env
nano .env  # 필요한 값 수정

# 4. 서버 실행 (테스트)
./start.sh

# 5. 자동 실행 설정 (선택사항)
sudo cp makepc-server.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable makepc-server
sudo systemctl start makepc-server
```

---

## 배포 후 확인사항

- [ ] 서버가 정상적으로 시작되는지 확인
- [ ] `http://외부IP:8000` 접속 가능한지 확인
- [ ] 관리자 로그인 페이지 접속 확인
- [ ] 방화벽 규칙 확인 (포트 8000 허용)
- [ ] systemd 서비스가 정상 작동하는지 확인

---

## 문제 해결

### 파일 권한 오류
```bash
sudo chown -R $USER:$USER /opt/makepc-server
chmod +x /opt/makepc-server/*.sh
```

### 포트 접속 불가
- GCP 콘솔 > 방화벽 규칙에서 포트 8000 허용 확인
- VM 인스턴스의 방화벽 태그 확인

### 서비스가 시작되지 않음
```bash
sudo journalctl -u makepc-server -f
```


