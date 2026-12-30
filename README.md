# 어떤 발음 오류가 ASR을 가장 어렵게 만드는가?

## 중국어·한국어 모어 화자의 영어 발음과 Whisper 인식 오류 비교

이 프로젝트는 비원어민 영어 음성에서 수동으로 주석된 발음 오류가 자동 음성 인식(ASR, automatic speech recognition)의 단어 오인식과 어떻게 연결되는지 살펴본다. 중국어 모어 화자와 한국어 모어 화자를 비교하고, 발음 오류의 유형(대체·삭제·첨가)에 따라 ASR이 단어를 잘못 인식하는 비율이 달라지는지도 확인한다.

> 이 저장소에는 원본 음성 데이터셋이 포함되어 있지 않다. 코드, 실제 실행으로 얻은 결과표, 그림만 포함한다.

## 연구 질문

1. 중국어 모어 화자와 한국어 모어 화자의 영어 발화를 Whisper가 인식할 때 단어 오류율(WER)에 차이가 있는가?
2. 수동 발음 오류 주석이 있는 단어는 그렇지 않은 단어보다 ASR에서 더 자주 잘못 인식되는가?
3. 대체(substitution), 삭제(deletion), 첨가(addition) 중 어떤 발음 오류 유형이 ASR 단어 오인식과 가장 강하게 연결되는가?

## 데이터

- 데이터셋: **L2-ARCTIC** 비원어민 영어 음성 코퍼스
- 사용한 배포본: L2-ARCTIC v5.0의 화자별 파일
- 공식 안내: <https://psi.engr.tamu.edu/l2-arctic-corpus/>
- 이 실험에서 사용한 미러: <https://huggingface.co/datasets/chikingsley/l2-arctic-release-v5.0>
- 라이선스 안내: 원본 배포본 기준 CC BY-NC 4.0. 데이터를 다시 배포하지 않으며, 사용자는 원본 출처에서 직접 받아 라이선스를 확인해야 한다.

수동 발음 주석이 있는 문장만 사용했다.

| 모어 | 화자 ID | 화자 수 | 화자당 문장 | 총 문장 |
|---|---|---:|---:|---:|
| 중국어(Mandarin) | BWC, LXC, NCC, TXHC | 4 | 150 | 600 |
| 한국어(Korean) | HJK, HKK, YDCK, YKWK | 4 | 150 | 600 |
| 합계 |  | 8 |  | 1,200 |

## 방법

1. 각 화자의 `annotation` 폴더에 있는 TextGrid 파일과 대응하는 음성·전사 파일을 연결해 1,200문장 manifest를 만들었다.
2. OpenAI Whisper 모델을 `faster-whisper`로 실행했다.
   - 모델: `tiny`, `base`
   - 실행 설정: CPU, int8, beam size 1, 언어 `en`
   - 44.1 kHz WAV를 16 kHz로 선형 리샘플링해 입력했다.
3. 전사문과 ASR 결과를 소문자화하고 구두점을 제거한 뒤 WER와 CER를 계산했다.
4. TextGrid의 `phones` 층에서 `correct,perceived,type` 형식의 발음 오류 라벨을 읽었다.
   - `s`: 대체(substitution)
   - `d`: 삭제(deletion)
   - `a`: 첨가(addition)
   - ARPAbet과 IPA 표기가 섞여 있어, 집계 전에 IPA를 ARPAbet으로 정규화하고 강세 숫자와 `*` 표시를 제거했다.
5. 음소 구간의 중간점이 속한 단어를 이용해 발음 오류를 단어에 연결했다.
6. ASR 결과와 주석의 단어열을 Levenshtein 정렬했다. 기준 단어가 대체되거나 삭제된 경우를 ASR 오인식으로 셌다.

WER 계산의 기준 단어 수는 11,269개이다. 단어 단위 분석은 TextGrid `words` 층의 단어열을 사용하므로 분모가 11,271개로 조금 다르다.

## 결과

### 1. 모어와 모델 크기에 따른 WER

| 모델 | 중국어 모어 화자 WER | 한국어 모어 화자 WER | 전체 WER |
|---|---:|---:|---:|
| Whisper tiny | 21.99% | 14.31% | 18.16% |
| Whisper base | 17.42% | 11.42% | 14.43% |

두 모델 모두에서 중국어 모어 화자 집단의 WER가 더 높았다. `base`가 `tiny`보다 두 집단 모두에서 낮은 WER를 보였지만, 집단 간 차이는 남아 있었다.

![모어별·모델별 WER](figures/fig1_wer_by_l1_model.png)

### 2. 발음 오류 유형별 개수

| 모어 | 대체 | 삭제 | 첨가 | 합계 |
|---|---:|---:|---:|---:|
| 중국어 모어 화자 | 1,796 | 275 | 140 | 2,211 |
| 한국어 모어 화자 | 986 | 47 | 44 | 1,077 |

같은 600문장씩을 비교했을 때 중국어 모어 화자 집단에 주석된 발음 오류가 더 많았다. 특히 삭제와 첨가의 개수 차이가 컸다.

![발음 오류 유형별 개수](figures/fig2_phone_error_counts.png)

### 3. 발음 오류와 ASR 단어 오인식

아래 수치는 Whisper `base` 결과이다.

| 단어 집단 | ASR 오인식 | 오인식률 |
|---|---:|---:|
| 발음 오류 없음 | 929 / 8,624 | 10.77% |
| 발음 오류 있음 | 492 / 2,647 | 18.59% |
| 대체 오류가 있는 단어 | 415 / 2,347 | 17.68% |
| 첨가 오류가 있는 단어 | 47 / 164 | 28.66% |
| 삭제 오류가 있는 단어 | 96 / 309 | 31.07% |

발음 오류가 주석된 단어는 오류가 없는 단어보다 ASR에서 더 자주 잘못 인식됐다. 유형별로는 삭제가 있는 단어의 오인식률이 가장 높았고, 첨가, 대체 순이었다. 한 단어에 여러 오류 유형이 함께 있을 수 있으므로 유형별 집단은 서로 겹칠 수 있다.

![발음 오류와 ASR 단어 오인식률](figures/fig3_word_error_rates.png)

## 해석

이 표본에서는 다음 세 가지가 함께 관찰됐다.

- 중국어 모어 화자 집단의 WER가 한국어 모어 화자 집단보다 높았다.
- 중국어 모어 화자 집단에는 삭제·첨가를 포함한 발음 오류 주석이 더 많았다.
- 삭제나 첨가가 있는 단어는 대체만으로 설명되는 경우보다 ASR 오인식률이 높았다.

따라서 이 결과는 “어떤 발음 오류가 있었는가”뿐 아니라 “음소가 빠졌는가, 또는 여분의 음소가 들어갔는가”도 ASR 오류를 이해하는 데 중요할 수 있음을 시사한다. 다만 아래 한계 때문에 인과관계로 단정하지 않는다.

## 한계

- 화자가 모어별 4명씩, 총 8명뿐이므로 결과를 모든 중국어·한국어 모어 화자에게 일반화할 수 없다.
- 낭독 음성만 사용했다. 자연스러운 대화 음성에서는 결과가 달라질 수 있다.
- Whisper `tiny`와 `base`, beam size 1, int8 설정만 비교했다. 더 큰 모델이나 다른 ASR 시스템에서는 양상이 달라질 수 있다.
- 문장 단위에서는 발음 오류 개수와 WER의 관계가 단조롭지 않았다. Whisper `base`에서 오류 0개 문장의 WER는 15.21%, 1개는 11.59%, 2개는 10.22%, 3개 이상은 15.35%였고, Pearson 상관계수는 0.0831이었다. 이는 주석 완전성의 화자별 차이 등 다른 요인이 섞였을 가능성을 보여준다. 그래서 이 프로젝트의 주요 해석은 문장 단위 상관이 아니라 단어 단위 비교에 둔다.
- 발음 오류 유형별 집단은 겹칠 수 있고, 삭제·첨가 집단의 단어 수가 대체 집단보다 적다.
- ASR 결과와 기준 단어열의 정렬에는 모호성이 있을 수 있다.
- 통계적 유의성 검정은 아직 수행하지 않았다.

## 저장소 구조

```text
.
├── README.md
├── requirements.txt
├── data/
│   └── README.md              # 데이터 배치 방법. 원본 데이터는 없음
├── figures/
│   ├── fig1_wer_by_l1_model.png
│   ├── fig2_phone_error_counts.png
│   └── fig3_word_error_rates.png
├── results/
│   ├── annotated1200_base.csv
│   ├── annotated1200_tiny.csv
│   ├── annotated1200_base_metrics.txt
│   ├── annotated1200_tiny_metrics.txt
│   ├── phone_errors.csv
│   ├── phone_error_words.csv
│   ├── analysis_base.txt
│   └── analysis_tiny.txt
└── scripts/
    ├── build_annotated_manifest.py
    ├── run_asr.py
    ├── evaluate.py
    ├── parse_phone_errors.py
    ├── analyze_step2.py
    └── make_figures.py
```

`build_manifest.py`와 `run_smoke.py`는 초기 점검용 스크립트이다.

## 재현 방법

### 1. 환경 준비

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 2. 데이터 배치

L2-ARCTIC 원본 출처에서 데이터를 직접 받은 뒤, 여덟 화자의 파일을 다음 구조로 푼다. 자세한 내용은 [`data/README.md`](data/README.md)를 참고한다.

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

### 3. Manifest와 발음 오류표 만들기

```bash
.venv/bin/python scripts/build_annotated_manifest.py
.venv/bin/python scripts/parse_phone_errors.py
```

### 4. ASR 실행

```bash
.venv/bin/python scripts/run_asr.py tiny
.venv/bin/python scripts/run_asr.py base
```

`run_asr.py`는 기존 결과 CSV가 있으면 이미 처리한 문장을 건너뛰고 이어서 실행한다. 처음부터 다시 실행하려면 기존 `results/annotated1200_tiny.csv`와 `results/annotated1200_base.csv`를 먼저 다른 이름으로 옮겨야 한다.

### 5. 평가와 분석

```bash
.venv/bin/python scripts/evaluate.py results/annotated1200_tiny.csv
.venv/bin/python scripts/evaluate.py results/annotated1200_base.csv
.venv/bin/python scripts/analyze_step2.py tiny
.venv/bin/python scripts/analyze_step2.py base
.venv/bin/python scripts/make_figures.py
```

그림 스크립트는 결과 파일을 직접 읽어 수치를 가져오므로, 표와 그림의 숫자가 서로 어긋나지 않도록 했다.

## 참고문헌

- Guanlong Zhao, Sinem Sonsaat, Alif Silpachai, Ivana Lucic, Evgeny Chukharev-Hudilainen, John Levis, and Ricardo Gutierrez-Osuna. “L2-ARCTIC: A Non-native English Speech Corpus.” *Proc. Interspeech 2018*, pp. 2783–2787. DOI: 10.21437/Interspeech.2018-1110.
- Alec Radford, Jong Wook Kim, Tao Xu, Greg Brockman, Christine McLeavey, and Ilya Sutskever. “Robust Speech Recognition via Large-Scale Weak Supervision.” arXiv:2212.04356, 2022.
