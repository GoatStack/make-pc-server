# Windows에서 GCP Linux 서버로 파일 업로드 가이드

## 방법 1: SCP 사용 (가장 간단)

### Windows PowerShell에서 실행

```powershell
# 전체 폴더 업로드
scp -r . username@외부IP주소:/opt/makepc-server/

# 예시
scp -r . ubuntu@34.123.45.67:/opt/makepc-server/
```

**주의사항:**
- 불필요한 파일도 함께 업로드됩니다
- `__pycache__`, `*.log`, `db/` 등도 업로드됨

---

## 방법 2: WinSCP 사용 (GUI, 추천)

### 1. WinSCP 다운로드
- [WinSCP 공식 사이트](https://winscp.net/)에서 다운로드
- 무료 SFTP/SCP 클라이언트

### 2. 연결 설정
1. WinSCP 실행
2. **새 세션** 클릭
3. 설정:
   - **파일 프로토콜**: SFTP
   - **호스트 이름**: 외부IP주소 (예: 34.123.45.67)
   - **사용자 이름**: ubuntu (또는 사용자명)
   - **비밀번호**: SSH 키 또는 비밀번호
4. **저장** 후 **로그인**

### 3. 파일 업로드
1. 왼쪽: 로컬 폴더 (C:\Users\3090\Desktop\Make-PC\server)
2. 오른쪽: 원격 폴더 (/opt/makepc-server)
3. 필요한 파일만 드래그 앤 드롭
4. 또는 전체 폴더를 드래그

**제외할 파일:**
- `__pycache__/`
- `*.log`
- `db/`
- `venv/`

---

## 방법 3: Git 사용 (가장 권장)

### 1. GitHub/GitLab에 저장소 생성
```bash
# 로컬에서 Git 초기화 (아직 안 했다면)
git init
git add .
git commit -m "Initial commit"
git remote add origin <your-repo-url>
git push -u origin main
```

### 2. GCP 서버에서 클론
```bash
# SSH 접속 후
cd /opt
sudo git clone <your-repo-url> makepc-server
sudo chown -R $USER:$USER makepc-server
cd makepc-server
```

**장점:**
- 버전 관리 가능
- 업데이트가 쉬움
- 불필요한 파일 자동 제외 (.gitignore)

---

## 방법 4: 압축 후 업로드

### 1. 폴더 압축 (PowerShell)
```powershell
# 7-Zip 또는 PowerShell 압축
Compress-Archive -Path * -DestinationPath server.zip -Exclude __pycache__,*.log,db,venv
```

### 2. 업로드
```powershell
scp server.zip username@외부IP주소:/tmp/
```

### 3. 서버에서 압축 해제
```bash
ssh username@외부IP주소
cd /opt
sudo mkdir makepc-server
sudo chown $USER:$USER makepc-server
cd makepc-server
unzip /tmp/server.zip
```

---

## 방법 5: gcloud CLI 사용 (GCP 전용)

### 1. gcloud CLI 설치
- [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) 다운로드

### 2. 업로드
```powershell
# PowerShell에서
gcloud compute scp --recurse . makepc-server:/opt/makepc-server --zone=asia-northeast3-a
```

---

## 추천 방법 비교

| 방법 | 장점 | 단점 | 추천도 |
|------|------|------|--------|
| **WinSCP** | GUI, 직관적, 파일 선택 가능 | 수동 작업 필요 | ⭐⭐⭐⭐⭐ |
| **Git** | 버전 관리, 업데이트 쉬움 | Git 저장소 필요 | ⭐⭐⭐⭐⭐ |
| **SCP** | 간단, 빠름 | 불필요한 파일도 업로드 | ⭐⭐⭐ |
| **압축 업로드** | 한 번에 업로드 | 압축/해제 과정 필요 | ⭐⭐⭐ |

---

## 업로드 후 서버에서 실행할 명령어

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

## 빠른 시작 (WinSCP 사용)

1. **WinSCP 다운로드 및 설치**
2. **연결 정보 입력:**
   - 호스트: GCP 외부 IP
   - 사용자: ubuntu (또는 사용자명)
   - 비밀번호: SSH 키 또는 비밀번호
3. **파일 업로드:**
   - 왼쪽: 로컬 폴더 선택
   - 오른쪽: `/opt/makepc-server` 폴더로 이동
   - 필요한 파일 드래그 앤 드롭
4. **서버에서 설치 실행**

---

## 문제 해결

### SSH 연결 오류
```bash
# SSH 키 확인
ssh-keygen -t rsa
ssh-copy-id username@외부IP주소
```

### 권한 오류
```bash
sudo chown -R $USER:$USER /opt/makepc-server
chmod +x /opt/makepc-server/*.sh
```

### 포트 문제
- GCP 콘솔에서 방화벽 규칙 확인
- 포트 8000 허용 확인

