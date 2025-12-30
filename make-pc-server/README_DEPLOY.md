# Make-PC 서버 GCP 배포 가이드

이 가이드는 Make-PC 서버를 Google Cloud Platform (GCP)에 배포하고 외부에서 접속할 수 있도록 설정하는 방법을 설명합니다.

## 목차
1. [사전 준비](#사전-준비)
2. [GCP VM 인스턴스 생성](#gcp-vm-인스턴스-생성)
3. [서버 설정](#서버-설정)
4. [방화벽 설정](#방화벽-설정)
5. [서버 실행](#서버-실행)
6. [자동 실행 설정 (systemd)](#자동-실행-설정-systemd)
7. [외부 접속 확인](#외부-접속-확인)

---

## 사전 준비

### 1. 필요한 도구
- GCP 계정 및 프로젝트
- `gcloud` CLI 도구 (선택사항, 웹 콘솔 사용 가능)
- SSH 클라이언트

### 2. 로컬에서 파일 준비
서버 디렉토리의 모든 파일을 준비합니다:
```
server/
├── __init__.py
├── database.py
├── main.py
├── models.py
├── templates/
├── requirements.txt
├── run.py
├── start.sh
└── .env.example
```

---

## GCP VM 인스턴스 생성

### 1. GCP 콘솔 접속
1. [GCP Console](https://console.cloud.google.com/) 접속
2. 프로젝트 선택 또는 생성

### 2. VM 인스턴스 생성
1. **Compute Engine** > **VM 인스턴스** 메뉴로 이동
2. **인스턴스 만들기** 클릭
3. 다음 설정 권장:
   - **이름**: `makepc-server`
   - **머신 유형**: `e2-micro` 또는 `e2-small` (무료 티어 가능)
   - **부팅 디스크**: Ubuntu 22.04 LTS
   - **방화벽**: HTTP 트래픽, HTTPS 트래픽 체크
4. **만들기** 클릭

### 3. 외부 IP 주소 확인
VM 인스턴스 목록에서 **외부 IP** 주소를 확인합니다. (예: `34.123.45.67`)

---

## 서버 설정

### 1. SSH 접속
```bash
# gcloud CLI 사용
gcloud compute ssh makepc-server

# 또는 일반 SSH
ssh username@외부IP주소
```

### 2. 시스템 업데이트
```bash
sudo apt update
sudo apt upgrade -y
```

### 3. Python 설치
```bash
sudo apt install python3 python3-pip python3-venv -y
```

### 4. 서버 파일 업로드
로컬에서 서버 파일을 GCP로 업로드합니다:

**방법 1: gcloud CLI 사용**
```bash
# 로컬에서 실행
gcloud compute scp --recurse ./server makepc-server:/opt/makepc-server
```

**방법 2: SCP 사용**
```bash
# 로컬에서 실행
scp -r ./server username@외부IP주소:/opt/makepc-server
```

**방법 3: Git 사용 (권장)**
```bash
# GCP 서버에서 실행
cd /opt
sudo git clone <your-repo-url> makepc-server
sudo chown -R $USER:$USER makepc-server
```

### 5. 가상환경 설정
```bash
cd /opt/makepc-server
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 6. 환경 변수 설정
```bash
# .env 파일 생성
cp env.example .env
nano .env
```

`.env` 파일 수정:
```env
MAKEPC_HOST=0.0.0.0
MAKEPC_PORT=8000
MAKEPC_RELOAD=false
MAKEPC_DB_FILE=sqlite:///makepc.db
MAKEPC_SESSION_SECRET=<강력한-랜덤-문자열>
MAKEPC_ADMIN_USER=admin
MAKEPC_ADMIN_PASS=<강력한-비밀번호>
MAKEPC_ADMIN_UNLOCK_CODE=<관리자-코드>
```

---

## 방화벽 설정

### 1. GCP 방화벽 규칙 생성
1. **VPC 네트워크** > **방화벽** 메뉴로 이동
2. **방화벽 규칙 만들기** 클릭
3. 설정:
   - **이름**: `allow-makepc-server`
   - **방향**: 수신
   - **대상**: 네트워크의 모든 인스턴스
   - **소스 IP 범위**: `0.0.0.0/0` (모든 IP 허용)
   - **프로토콜 및 포트**: TCP, 포트 `8000`
4. **만들기** 클릭

### 2. VM 인스턴스 방화벽 태그 (선택사항)
VM 인스턴스에 방화벽 태그를 추가하여 특정 규칙만 적용할 수 있습니다.

---

## 서버 실행

### 수동 실행
```bash
cd /opt/makepc-server
source venv/bin/activate
python run.py
```

또는 스크립트 사용:
```bash
chmod +x start.sh
./start.sh
```

### 백그라운드 실행 (임시)
```bash
nohup python run.py > server.log 2>&1 &
```

---

## 자동 실행 설정 (systemd)

서버가 재부팅 후에도 자동으로 실행되도록 systemd 서비스를 설정합니다.

### 1. 서비스 파일 복사
```bash
sudo cp makepc-server.service /etc/systemd/system/
```

### 2. 서비스 파일 수정 (필요시)
```bash
sudo nano /etc/systemd/system/makepc-server.service
```

경로와 사용자를 실제 환경에 맞게 수정:
- `WorkingDirectory`: `/opt/makepc-server`
- `User`: `www-data` 또는 `ubuntu` (실제 사용자)
- `ExecStart`: Python 경로 확인

### 3. 서비스 활성화
```bash
# systemd 재로드
sudo systemctl daemon-reload

# 서비스 시작
sudo systemctl start makepc-server

# 부팅 시 자동 시작 설정
sudo systemctl enable makepc-server

# 상태 확인
sudo systemctl status makepc-server
```

### 4. 서비스 관리 명령어
```bash
# 서비스 시작
sudo systemctl start makepc-server

# 서비스 중지
sudo systemctl stop makepc-server

# 서비스 재시작
sudo systemctl restart makepc-server

# 로그 확인
sudo journalctl -u makepc-server -f
```

---

## 외부 접속 확인

### 1. 서버 상태 확인
```bash
# 서버 로그 확인
sudo journalctl -u makepc-server -n 50

# 포트 확인
sudo netstat -tlnp | grep 8000
```

### 2. 브라우저에서 접속
외부 IP 주소와 포트를 사용하여 접속:
```
http://외부IP주소:8000
```

예: `http://34.123.45.67:8000`

### 3. 클라이언트 프로그램 설정
Windows 클라이언트 프로그램의 서버 URL을 다음과 같이 설정:
```
http://외부IP주소:8000
```

---

## 보안 권장사항

### 1. HTTPS 설정 (선택사항)
프로덕션 환경에서는 Nginx를 리버스 프록시로 사용하고 Let's Encrypt로 SSL 인증서를 발급받는 것을 권장합니다.

### 2. 방화벽 제한
특정 IP만 허용하려면 방화벽 규칙의 **소스 IP 범위**를 제한하세요.

### 3. 관리자 계정 변경
초기 설정 후 반드시 관리자 계정 정보를 변경하세요:
- 관리자 웹 페이지: `http://외부IP주소:8000/admin/login`
- 기본 계정: `admin` / `admin`
- 로그인 후 사용자 관리에서 변경

### 4. 세션 시크릿 변경
`.env` 파일의 `MAKEPC_SESSION_SECRET`을 강력한 랜덤 문자열로 변경하세요.

---

## 문제 해결

### 서버가 시작되지 않음
```bash
# 로그 확인
sudo journalctl -u makepc-server -n 100

# 수동 실행하여 오류 확인
cd /opt/makepc-server
source venv/bin/activate
python run.py
```

### 외부에서 접속 불가
1. 방화벽 규칙 확인 (GCP 콘솔)
2. VM 인스턴스 방화벽 태그 확인
3. 서버가 0.0.0.0으로 바인딩되었는지 확인
4. 포트가 올바르게 열려있는지 확인

### 포트 충돌
다른 포트 사용:
```bash
export MAKEPC_PORT=8080
python run.py
```

---

## 추가 리소스

- [FastAPI 공식 문서](https://fastapi.tiangolo.com/)
- [GCP Compute Engine 문서](https://cloud.google.com/compute/docs)
- [systemd 서비스 관리](https://www.freedesktop.org/software/systemd/man/systemd.service.html)

