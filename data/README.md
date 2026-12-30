# 데이터 배치 안내

이 저장소에는 L2-ARCTIC 원본 음성, 전사, 주석 파일이 들어 있지 않다.

공식 안내 페이지(<https://psi.engr.tamu.edu/l2-arctic-corpus/>)에서 데이터와 라이선스를 확인한 뒤 직접 받아야 한다. 이 실험에서는 L2-ARCTIC v5.0 화자별 파일을 사용했다.

받은 파일을 푼 뒤 다음 구조로 배치한다.

```text
data/extracted/
├── BWC/
│   ├── wav/
│   ├── transcript/
│   └── annotation/
├── LXC/
├── NCC/
├── TXHC/
├── HJK/
├── HKK/
├── YDCK/
└── YKWK/
```

그다음 저장소 루트에서 아래 명령을 실행하면 수동 주석이 있는 1,200문장의 manifest가 만들어진다.

```bash
.venv/bin/python scripts/build_annotated_manifest.py
```
