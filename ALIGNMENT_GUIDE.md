# 🎯 音声-テキストアライメントガイド

## 問題: なぜアライメントが重要なのか？

### 学習に必要な情報

音声クローニングでは、以下の対応関係を学習する必要があります：

```
音声波形: [========================================]
時間軸:    0s    1s    2s    3s    4s    5s
           |-----|-----|-----|-----|-----|
単語:      こん  にち  は    今日  は
音素:      k o N n i ch i h a k yo: w a
```

**アライメントなし（現状の問題）:**
```
音声: [全体5秒の波形]
テキスト: "こんにちは今日は"
         ↓
モデル: どの音がいつ発音されたか分からない ❌
```

**アライメントあり（修正後）:**
```
音声: [全体5秒の波形]
テキスト: "こんにちは" (0.0-2.5s)、"今日は" (2.5-5.0s)
         ↓
モデル: 各単語のタイミングが分かる ✅
```

## 🔧 実装方法

### 方法1: Whisperによるアライメント（実装済み）

**仕組み:**
1. Whisperで音声を解析
2. `word_timestamps=True` で単語レベルのタイムスタンプ取得
3. 各単語の開始・終了時刻を記録

**使い方:**
```bash
# アライメント付きで処理（推奨）
python scripts/prepare_data.py --use-whisper
```

**出力例（metadata.json）:**
```json
{
  "audio_file": "wavs/audio_00001.wav",
  "text": "こんにちは今日は良い天気ですね",
  "duration": 5.2,
  "alignment": {
    "text": "こんにちは今日は良い天気ですね",
    "duration": 5.2,
    "word_timestamps": [
      {"word": "こんにちは", "start": 0.0, "end": 1.8},
      {"word": "今日は", "start": 1.8, "end": 2.8},
      {"word": "良い", "start": 2.8, "end": 3.6},
      {"word": "天気ですね", "start": 3.6, "end": 5.2}
    ],
    "alignment_method": "whisper"
  }
}
```

### 方法2: Montreal Forced Aligner（MFA）- 高精度

**特徴:**
- 音素レベルのアライメント
- より正確なタイミング
- 多言語対応の事前学習済みモデル
- 日本語トークナイザーサポート

**セットアップ:**

このプロジェクトはPoetryで管理されているため、以下の方法でインストールできます：

```bash
# 方法1: Poetryでインストール（推奨 - このプロジェクト用）
poetry add montreal-forced-aligner

# インストール確認
poetry run mfa version

# または、Poetry環境内で直接実行
poetry shell
mfa version
```

**代替方法（conda環境を使用する場合）:**
```bash
# condaでインストール
conda install -c conda-forge montreal-forced-aligner

# または、conda環境を作成
conda create -n aligner -c conda-forge montreal-forced-aligner
conda activate aligner

# インストール確認
mfa version
```

**日本語用の追加セットアップ:**

日本語は単語境界がないため、トークナイザーが必要です：

```bash
# 日本語トークナイザーモデルのダウンロード
mfa model download tokenizer japanese_mfa

# 日本語音響モデルと辞書のダウンロード（利用可能な場合）
mfa model download acoustic japanese_mfa
mfa model download dictionary japanese_mfa

# 利用可能なモデルを確認
mfa model list
```

**使用:**

**重要:** 以下の `corpus_dir`, `tokenized_dir`, `output_dir` は実際のディレクトリパスに置き換えてください。

**コーパスディレクトリの構造:**
```
corpus_dir/
├── audio_001.wav
├── audio_001.txt  # 対応するテキストファイル
├── audio_002.wav
└── audio_002.txt
```

**実行例:**
```bash
# ステップ1: テキストをトークナイズ（日本語の場合）
# corpus_dir: 音声ファイル(.wav)とテキストファイル(.txt)のペアがあるディレクトリ
# japanese_mfa: トークナイザーモデル名
# tokenized_dir: トークナイズ結果の出力先
mfa tokenize \
  data/raw \
  japanese_mfa \
  data/tokenized

# ステップ2: アライメント実行
# tokenized_dir: トークナイズされたコーパス
# japanese_mfa: 音響モデル名
# japanese_mfa: 辞書名
# output_dir: TextGrid出力先
mfa align \
  --clean \
  data/tokenized \
  japanese_mfa \
  japanese_mfa \
  data/aligned

# 出力: TextGrid形式のアライメントファイル（data/aligned/*.TextGrid）
```

**参考リンク:**
- 公式ドキュメント: https://montreal-forced-aligner.readthedocs.io/
- GitHub: https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner
- チュートリアル: https://eleanorchodroff.com/tutorial/montreal-forced-aligner.html

### 方法3: Julius（日本語特化）

**特徴:**
- 日本語音声認識に特化
- 軽量・高速
- 音素レベルのアライメント
- オープンソース（無料）
- 複数のツールキットが利用可能

---

## 🔧 Julius 3つのアプローチ

Juliusには用途に応じて3つの使い方があります：

### アプローチ1: Dictation-kit（音声認識・デモ用）

**用途:** リアルタイム音声認識のテスト、音響モデルの動作確認

**セットアップ:**
```bash
# Git LFSのインストール（必須）
sudo apt-get install git-lfs
git lfs install

# Dictation-kitのクローン（約850MB）
cd /path/to/your/project
git clone https://github.com/julius-speech/dictation-kit.git
cd dictation-kit
```

**動作確認:**
```bash
# Linux環境でGMM版を起動（軽量）
./run-linux-gmm.sh

# または、DNN版を起動（高精度だが重い）
./run-linux-dnn.sh

# マイクに向かって話すと認識結果が表示される
# 例: 「こんにちは今日は良い天気ですね」
```

**含まれるモデル:**
- 音響モデル: JNAS学習済みGMM/DNN-HMM
- 言語モデル: BCCWJ学習済み60k語彙N-gram
- 辞書: 日本語60,000単語

**注意:** Dictation-kitは**リアルタイム認識用**であり、強制アライメントには直接使えません。ただし、音響モデルと辞書は他のツールで利用可能です。

---

### アプローチ2: Julius Segmentation-kit（強制アライメント専用）⭐推奨

**用途:** 音声ファイルとテキストから音素レベルのアライメントを生成

**セットアップ:**
```bash
# Segmentation-kitのクローン
git clone https://github.com/julius-speech/segmentation-kit.git
cd segmentation-kit

# 日本語モデルのダウンロード
# モデルはdictation-kitから流用可能
```

**ディレクトリ構成:**
```
segmentation-kit/
├── segment_julius.pl    # メインスクリプト
├── segment_adapt.pl     # 話者適応版
├── wav/                 # 音声ファイル配置
├── txt/                 # テキストファイル配置
└── lab/                 # 出力ラベルファイル
```

**使用方法:**

**ステップ1: データ準備**
```bash
# 音声ファイルとテキストファイルを配置
mkdir -p wav txt lab

# 音声ファイル（16kHz, 16bit, mono WAV推奨）
cp /path/to/audio_001.wav wav/
cp /path/to/audio_002.wav wav/

# テキストファイル（UTF-8, 音声と同名）
echo "こんにちは今日は良い天気ですね" > txt/audio_001.txt
echo "機械学習は面白いです" > txt/audio_002.txt
```

**ステップ2: 音声の前処理（必要に応じて）**
```bash
# 16kHz, 16bit, monoに変換
for f in wav/*.wav; do
  ffmpeg -i "$f" -ar 16000 -ac 1 -sample_fmt s16 "wav/$(basename $f .wav)_16k.wav"
done
```

**ステップ3: アライメント実行**
```bash
# 基本的な実行
perl segment_julius.pl \
  -h dictation-kit/model/phone_m/jnas-tri-3k16-gid.binhmm \
  -d dictation-kit/model/lang_m/bccwj.60k.htkdic \
  wav/audio_001.wav \
  txt/audio_001.txt

# 出力: lab/audio_001.lab（音素レベルのタイムスタンプ）
```

**ステップ4: バッチ処理**
```bash
# 複数ファイルを一括処理
for wav in wav/*.wav; do
  base=$(basename "$wav" .wav)
  if [ -f "txt/${base}.txt" ]; then
    perl segment_julius.pl \
      -h dictation-kit/model/phone_m/jnas-tri-3k16-gid.binhmm \
      -d dictation-kit/model/lang_m/bccwj.60k.htkdic \
      "$wav" \
      "txt/${base}.txt" \
      > "lab/${base}.lab"
    echo "Processed: $base"
  fi
done
```

**出力形式（.labファイル）:**
```
0 1250000 silB
1250000 1450000 k
1450000 1650000 o
1650000 1850000 N
1850000 2150000 n
2150000 2350000 i
...
```
※ 時間は100ナノ秒単位（10,000,000 = 1秒）

**Pythonで読み込み:**
```python
def read_julius_lab(lab_file):
    """Julius .labファイルを読み込む"""
    alignments = []
    with open(lab_file, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 3:
                start = int(parts[0]) / 10000000.0  # 秒に変換
                end = int(parts[1]) / 10000000.0
                phone = parts[2]
                alignments.append({
                    'phone': phone,
                    'start': start,
                    'end': end
                })
    return alignments

# 使用例
alignments = read_julius_lab('lab/audio_001.lab')
for a in alignments[:5]:
    print(f"{a['phone']}: {a['start']:.3f}s - {a['end']:.3f}s")
```

---

### アプローチ3: pyJuliusAlign（Python統合）

**用途:** Pythonスクリプトから直接Juliusを使用

**特徴:**
- Cabochaと統合（形態素解析 → 読み仮名変換）
- Pythonから簡単に呼び出せる
- 日本語テキストから自動で発音情報を生成

**セットアップ:**
```bash
# pyJuliusAlignのインストール
pip install pyjuliusalign

# Cabochaのインストール（形態素解析用）
sudo apt-get install cabocha libcabocha-dev
pip install cabocha-python

# Juliusのインストール
sudo apt-get install julius julius-voxforge
```

**使用例:**
```python
from pyjuliusalign import JuliusAligner

# アライナーの初期化
aligner = JuliusAligner()

# 音声ファイルとテキストからアライメント取得
result = aligner.align(
    audio_file='audio_001.wav',
    text='こんにちは今日は良い天気ですね'
)

# 結果の表示
for word in result['words']:
    print(f"{word['word']}: {word['start']:.2f}s - {word['end']:.2f}s")

# 音素レベルの情報も取得可能
for phone in result['phones']:
    print(f"{phone['phone']}: {phone['start']:.3f}s - {phone['end']:.3f}s")
```

**注意:** pyJuliusAlignはメンテナンスが活発ではない可能性があります。最新の互換性を確認してください。

---

## 📊 Julius 3つのアプローチ比較

| アプローチ | 用途 | 難易度 | 精度 | 速度 | 推奨度 |
|-----------|------|--------|------|------|--------|
| **Dictation-kit** | リアルタイム認識 | ★☆☆☆☆ | ★★★☆☆ | ★★★★★ | デモ用 |
| **Segmentation-kit** | 強制アライメント | ★★★☆☆ | ★★★★☆ | ★★★★☆ | ⭐**推奨** |
| **pyJuliusAlign** | Python統合 | ★★☆☆☆ | ★★★☆☆ | ★★★☆☆ | 要検証 |

---

## 🎯 実践的なワークフロー（Segmentation-kit使用）

### 完全な手順

```bash
# 1. 環境準備
cd /home/t.shirota/workspace/VoiceCloneProject
git clone https://github.com/julius-speech/segmentation-kit.git

# 2. ディレクトリ作成
cd segmentation-kit
mkdir -p wav txt lab

# 3. 音声データをコピー＆変換
cp ../data/raw/*.wav wav/
for f in wav/*.wav; do
  base=$(basename "$f" .wav)
  # 16kHz, mono, 16bitに変換
  ffmpeg -i "$f" -ar 16000 -ac 1 -sample_fmt s16 "wav/${base}_16k.wav" -y
  rm "$f"
  mv "wav/${base}_16k.wav" "wav/${base}.wav"
done

# 4. テキストファイルを配置
# 各音声ファイルに対応するテキストを作成
# 例: wav/sample_001.wav → txt/sample_001.txt

# 5. バッチアライメント実行
for wav in wav/*.wav; do
  base=$(basename "$wav" .wav)
  if [ -f "txt/${base}.txt" ]; then
    perl segment_julius.pl \
      -h ../dictation-kit/model/phone_m/jnas-tri-3k16-gid.binhmm \
      -d ../dictation-kit/model/lang_m/bccwj.60k.htkdic \
      "$wav" \
      "txt/${base}.txt" \
      > "lab/${base}.lab"
    echo "✓ Processed: $base"
  else
    echo "✗ Missing text for: $base"
  fi
done

# 6. 結果確認
ls -lh lab/
head -20 lab/sample_001.lab
```

### 結果をGPT-SoVITS用に変換

```python
import json
import os

def convert_julius_to_metadata(lab_dir, wav_dir, output_file):
    """Julius .labファイルをmetadata.jsonに変換"""
    metadata = []
    
    for lab_file in os.listdir(lab_dir):
        if not lab_file.endswith('.lab'):
            continue
            
        base_name = lab_file.replace('.lab', '')
        wav_file = os.path.join(wav_dir, f"{base_name}.wav")
        
        if not os.path.exists(wav_file):
            continue
        
        # .labファイル読み込み
        phones = []
        with open(os.path.join(lab_dir, lab_file), 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 3:
                    phones.append({
                        'phone': parts[2],
                        'start': int(parts[0]) / 10000000.0,
                        'end': int(parts[1]) / 10000000.0
                    })
        
        # テキスト読み込み
        txt_file = os.path.join(lab_dir.replace('lab', 'txt'), f"{base_name}.txt")
        with open(txt_file, 'r', encoding='utf-8') as f:
            text = f.read().strip()
        
        # メタデータ作成
        metadata.append({
            'audio_file': wav_file,
            'text': text,
            'duration': phones[-1]['end'] if phones else 0,
            'alignment': {
                'method': 'julius',
                'phone_timestamps': phones
            }
        })
    
    # 保存
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    print(f"Converted {len(metadata)} files to {output_file}")

# 実行
convert_julius_to_metadata(
    lab_dir='segmentation-kit/lab',
    wav_dir='segmentation-kit/wav',
    output_file='data/train/metadata_julius.json'
)
```

---

## 参考リンク

- **Julius公式:** https://github.com/julius-speech/julius
- **Dictation Kit:** https://github.com/julius-speech/dictation-kit
- **Segmentation Kit:** https://github.com/julius-speech/segmentation-kit
- **pyJuliusAlign:** https://github.com/timmahrt/pyJuliusAlign
- **Julius Book (日本語ドキュメント):** https://julius.osdn.jp/juliusbook/ja/
- **OSDN (代替ダウンロード):** https://osdn.net/projects/julius/

---

## 🎯 推奨アプローチ

### ケース1: 簡単に始めたい

**Whisperのword_timestamps使用**
```bash
python scripts/prepare_data.py --use-whisper
```

**メリット:**
- セットアップが簡単
- 追加ソフト不要
- まあまあの精度

**デメリット:**
- 音素レベルではない
- 精度はMFAより低い

### ケース2: 最高品質を目指す

**MFAでアライメント → 学習**

**ステップ1: データ準備**
```bash
# テキストファイルのみで処理
python scripts/prepare_data.py
```

**ステップ2: MFAでアライメント**
```bash
# MFA実行
mfa align \
  data/train/wavs \
  data/train/transcript.txt \
  japanese_mfa \
  japanese_mfa \
  data/train/textgrids
```

**ステップ3: TextGrid読み込み**
```python
# TextGridからアライメント情報を読み込み
from praatio import textgrid

tg = textgrid.openTextgrid('audio_00001.TextGrid', includeEmptyIntervals=False)
word_tier = tg.getTier('words')

for word in word_tier.entries:
    print(f"{word.label}: {word.start}s - {word.end}s")
```

### ケース3: バランス重視

**テキストファイル + Whisperアライメント（推奨）**

```bash
# テキストは正確、アライメントはWhisper
python scripts/prepare_data.py \
  --use-whisper
```

**仕組み:**
1. テキストファイルから正確なテキスト取得 ✅
2. Whisperでタイムスタンプ取得 ✅
3. 両方の利点を活用

**data/raw/の構成:**
```
data/raw/
├── recording_01.wav
├── recording_01.txt  ← 正確なテキスト
├── recording_02.wav
└── recording_02.txt
```

### ケース4: 日本語特化・音素レベル

**Julius Segmentation-kitで高精度アライメント**

```bash
# ステップ1: Segmentation-kitセットアップ
git clone https://github.com/julius-speech/segmentation-kit.git
cd segmentation-kit
mkdir -p wav txt lab

# ステップ2: データ配置
cp ../data/raw/*.wav wav/
# 各音声に対応する.txtファイルを作成

# ステップ3: アライメント実行
for wav in wav/*.wav; do
  base=$(basename "$wav" .wav)
  perl segment_julius.pl \
    -h ../dictation-kit/model/phone_m/jnas-tri-3k16-gid.binhmm \
    -d ../dictation-kit/model/lang_m/bccwj.60k.htkdic \
    "$wav" "txt/${base}.txt" > "lab/${base}.lab"
done
```

**メリット:**
- 音素レベルの高精度アライメント ✅
- 日本語に最適化 ✅
- 軽量・高速 ✅
- オープンソース（無料）✅

**デメリット:**
- セットアップがやや複雑
- Perlスクリプトの実行が必要

## 📊 精度比較

| 方法 | 精度 | 速度 | セットアップ | 日本語対応 | 用途 |
|------|------|------|------------|-----------|------|
| **Whisper** | ★★★☆☆ | ★★★★☆ | ★★★★★ | ★★★★☆ | 単語レベル |
| **MFA** | ★★★★★ | ★★★☆☆ | ★★☆☆☆ | ★★★★☆ | 音素レベル |
| **Julius Segmentation** | ★★★★☆ | ★★★★☆ | ★★★☆☆ | ★★★★★ | 音素レベル |
| **Julius Dictation** | ★★★☆☆ | ★★★★★ | ★★★★☆ | ★★★★★ | リアルタイム認識 |
| **pyJuliusAlign** | ★★★☆☆ | ★★★☆☆ | ★★☆☆☆ | ★★★★★ | Python統合 |

## 🔍 アライメント品質の確認

### 可視化スクリプト

```python
# visualize_alignment.py
import json
import matplotlib.pyplot as plt
import librosa
import librosa.display
import numpy as np

def visualize_alignment(audio_path, metadata_entry):
    # 音声読み込み
    y, sr = librosa.load(audio_path, sr=32000)
    
    # スペクトログラム
    D = librosa.stft(y)
    S_db = librosa.amplitude_to_db(np.abs(D), ref=np.max)
    
    # プロット
    plt.figure(figsize=(14, 8))
    
    # スペクトログラム
    plt.subplot(2, 1, 1)
    librosa.display.specshow(S_db, sr=sr, x_axis='time', y_axis='hz')
    plt.colorbar(format='%+2.0f dB')
    plt.title('Spectrogram with Word Boundaries')
    
    # 単語境界線を描画
    if metadata_entry['alignment']['word_timestamps']:
        for word_info in metadata_entry['alignment']['word_timestamps']:
            plt.axvline(x=word_info['start'], color='r', linestyle='--', alpha=0.7)
            plt.text(
                word_info['start'], 
                plt.ylim()[1] * 0.9, 
                word_info['word'],
                rotation=90, 
                verticalalignment='top'
            )
    
    # 波形
    plt.subplot(2, 1, 2)
    librosa.display.waveshow(y, sr=sr)
    plt.title('Waveform')
    
    if metadata_entry['alignment']['word_timestamps']:
        for word_info in metadata_entry['alignment']['word_timestamps']:
            plt.axvline(x=word_info['start'], color='r', linestyle='--', alpha=0.7)
    
    plt.tight_layout()
    plt.savefig('alignment_visualization.png', dpi=150)
    print("Saved: alignment_visualization.png")

# 使用例
with open('data/train/metadata.json', 'r') as f:
    metadata = json.load(f)

visualize_alignment(
    'data/train/wavs/audio_00001.wav',
    metadata[0]
)
```

### 実行
```bash
python visualize_alignment.py
```

## ⚠️ よくある問題

### 問題1: アライメントがずれている

**原因:**
- ノイズが多い
- 音質が悪い
- 話すスピードが不均一

**解決策:**
```bash
# より良い録音で再収録
# または、MFAを使用して精度向上
```

### 問題2: 単語の区切りが不自然

**原因:**
- Whisperの日本語単語分割の限界

**解決策:**
```bash
# MFAで音素レベルのアライメントを使用
mfa align ...
```

### 問題3: アライメント情報がない

**確認:**
```bash
# metadata.jsonを確認
cat data/train/metadata.json | jq '.[0].alignment'

# 出力が空の場合
# → --use-whisper オプションを付けて再実行
python scripts/prepare_data.py --use-whisper
```

## 🎯 実践的なワークフロー

### ステップ1: 高品質な録音

```
原稿作成 → クリアに録音 → テキストファイルと配置
```

### ステップ2: アライメント付きデータ準備

```bash
# テキスト + Whisperアライメント
python scripts/prepare_data.py --use-whisper
```

### ステップ3: アライメント確認

```bash
# 統計確認
python scripts/utils.py stats

# サンプル可視化
python visualize_alignment.py
```

### ステップ4: 学習

```bash
# アライメント情報を使って学習
python scripts/train.py --epochs 100
```

## 📈 アライメントの重要性

**アライメントなし:**
```
学習時間: 長い
品質: 中程度
安定性: 低い
```

**アライメントあり:**
```
学習時間: 短い  ✅
品質: 高い      ✅
安定性: 高い    ✅
```

## 💡 まとめ

1. **初心者:** Whisperのword_timestamps使用
   ```bash
   python scripts/prepare_data.py --use-whisper
   ```

2. **中級者:** テキストファイル + Whisperアライメント
   ```bash
   # テキストは正確、アライメントはWhisper
   python scripts/prepare_data.py --use-whisper
   ```

3. **上級者（多言語）:** MFAで音素レベルアライメント
   ```bash
   mfa tokenize data/raw japanese_mfa data/tokenized
   mfa align data/tokenized japanese_mfa japanese_mfa data/aligned
   ```

4. **上級者（日本語特化）:** Julius Segmentation-kitで音素レベルアライメント
   ```bash
   # Segmentation-kitで高精度な日本語アライメント
   cd segmentation-kit
   perl segment_julius.pl \
     -h ../dictation-kit/model/phone_m/jnas-tri-3k16-gid.binhmm \
     -d ../dictation-kit/model/lang_m/bccwj.60k.htkdic \
     wav/audio.wav txt/audio.txt > lab/audio.lab
   ```

**アライメントは音声クローニングの品質を大きく左右します！**

---

**正確なアライメントで高品質な音声生成を！** 🎤✨
