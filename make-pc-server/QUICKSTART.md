# 빠른 시작 가이드

## 로컬에서 테스트 실행

### 1. 의존성 설치
```bash
# Windows
pip install -r requirements.txt

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. 서버 실행
```bash
# Windows
start.bat

# Linux/Mac
./start.sh

# 또는 직접 실행
python run.py
```

### 3. 접속 확인
브라우저에서 `http://localhost:8000` 접속

---

## GCP 서버에 배포

### 빠른 배포 (5분)

1. **GCP VM 인스턴스 생성**
   - Ubuntu 22.04 LTS
   - HTTP 트래픽 허용

2. **SSH 접속 후 설치**
   ```bash
   # 파일 업로드 후
   cd /opt/makepc-server
   chmod +x install.sh
   ./install.sh
   ```

3. **서버 실행**
   ```bash
   ./start.sh
   ```

4. **방화벽 설정**
   - GCP 콘솔 > 방화벽 규칙
   - TCP 포트 8000 허용

5. **외부 IP로 접속**
   - `http://외부IP주소:8000`

자세한 내용은 `README_DEPLOY.md` 참조

---

## Windows 클라이언트 설정

클라이언트 프로그램의 서버 URL을 다음과 같이 설정:

```
http://서버외부IP:8000
```

예: `http://34.123.45.67:8000`

---

## 자동 실행 설정 (선택사항)

서버 재부팅 후 자동 실행:

```bash
sudo cp makepc-server.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable makepc-server
sudo systemctl start makepc-server
```

---

## 문제 해결

### 포트가 이미 사용 중
```bash
# 다른 포트 사용
export MAKEPC_PORT=8080
python run.py
```

### 외부 접속 불가
1. 방화벽 규칙 확인 (GCP 콘솔)
2. 서버가 `0.0.0.0`으로 바인딩되었는지 확인
3. 포트가 올바르게 열려있는지 확인

### 서비스가 시작되지 않음
```bash
# 로그 확인
sudo journalctl -u makepc-server -f
```


