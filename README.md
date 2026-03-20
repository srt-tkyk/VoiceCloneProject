# VoiceCloneProject

日本語特化の**音声クローニング実験リポジトリ**です。
特定話者の音声サンプルから声の特徴を学習し、任意のテキストをその話者の声で読み上げます。

## 実験の目的

本プロジェクトは以下を検証することを目的としています。

1. **ゼロショット音声クローニング**: 少量の参照音声（数秒〜数分）から話者の声質を再現できるか
2. **ファインチューニングによる品質向上**: XTTS v2 を対象話者のデータでファインチューニングすることで、ゼロショットと比較してどれだけ品質が向上するか
3. **日本語 TTS の精度**: 日本語テキストに対して自然なイントネーション・発音が得られるか
4. **アライメント手法の比較**: Whisper / Julius / MFA それぞれのアライメント精度と学習品質への影響を比較する

## システム構成

```
録音データ (data/raw/)
    │
    ▼
データ準備 (scripts/prepare_data.py)
  └── テキストファイル優先、Whisper フォールバック
    │
    ▼
音素アライメント
  ├── Whisper  (word-level timestamp, セットアップ容易)
  ├── Julius   (日本語特化, 音素レベル)
  └── MFA      (最高精度, セットアップ複雑)
    │
    ▼
ファインチューニング (scripts/train_xtts.py)
  └── Coqui TTS XTTS v2 の GPT コンポーネントを学習
    │
    ▼
音声生成
  ├── Web UI  (voice_app.py: Streamlit)
  └── CLI     (scripts/tts_inference.py)
```

## セットアップ

### 前提条件

- Python 3.11+
- CUDA 対応 GPU（推奨）または CPU
- Julius（音素アライメント用、オプション）

### インストール

```bash
# リポジトリのクローン
git clone https://github.com/srt-tkyk/VoiceCloneProject.git
cd VoiceCloneProject

# 仮想環境の作成と依存ライブラリのインストール
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Julius のセットアップ（オプション）

Julius による音素レベルアライメントを使用する場合:

```bash
# Julius セグメンテーションキットのクローン
git clone https://github.com/julius-speech/segmentation-kit.git

# Julius 辞書キットのクローン（2GB+）
git clone https://github.com/julius-speech/dictation-kit.git
```

## 使い方

### 1. データ準備

`data/raw/` に音声ファイルと対応するテキストファイルを配置します（`.gitignore` によりローカルのみ保持）:

```
data/raw/
├── recording_01.wav    # 録音音声
├── recording_01.txt    # 対応するテキスト（原稿）
├── recording_02.wav
└── recording_02.txt
```

```bash
# テキストファイル優先でデータ準備（推奨）
python scripts/prepare_data.py

# Whisper アライメントも同時に取得する場合
python scripts/prepare_data.py --use-whisper
```

### 2. Julius による音素アライメント（オプション）

```bash
bash scripts/prepare_julius.sh
python prepare.py
```

### 3. アライメントの可視化・確認

```bash
# 統計表示
python visualize_alignment.py --stats-only

# スペクトログラム + 単語境界の可視化
python visualize_alignment.py --num-samples 5
```

### 4. XTTS v2 ファインチューニング

```bash
python scripts/train_xtts.py --epochs 10 --batch_size 2 --language ja
```

HuggingFace から XTTS v2 のベースモデルが自動的にダウンロードされます。
学習済みモデルは `models/custom_tts/run/training/` に保存されます。

### 5. 音声生成

**Web UI（推奨）:**

```bash
streamlit run voice_app.py
```

ブラウザが開き、以下の操作が可能です:
- ベースモデル / ファインチューニング済みモデルの切り替え
- 参照音声の選択（`data/raw/` の wav ファイル）
- テキスト入力 → 音声生成
- 生成履歴・お気に入り管理

**CLI:**

```bash
# ゼロショット（参照音声のみ）
python scripts/tts_inference.py \
  --text "こんにちは、テストです。" \
  --speaker_wav data/raw/recording_01.wav \
  --output result.wav

# ファインチューニング済みモデルを使用
python scripts/tts_inference.py \
  --text "こんにちは、テストです。" \
  --speaker_wav data/raw/recording_01.wav \
  --checkpoint_dir models/custom_tts/run/training/run_01 \
  --output result_ft.wav
```

## ディレクトリ構成

```
VoiceCloneProject/
├── scripts/
│   ├── prepare_data.py       # データ前処理（テキスト読み込み + Whisper アライメント）
│   ├── prepare_julius.sh     # Julius 音素アライメント実行
│   ├── train.py              # スキャフォールド学習スクリプト
│   ├── train_xtts.py         # XTTS v2 ファインチューニング（本番用）
│   ├── tts_inference.py      # CLI 推論スクリプト（XTTS v2）
│   └── inference.py          # スキャフォールド推論スクリプト
├── voice_app.py              # Streamlit Web UI
├── prepare.py                # Julius lab → metadata.json 変換
├── prepare_julius_metadata.py # Julius メタデータ前処理
├── visualize_alignment.py    # アライメント可視化
├── config.yaml               # 学習設定
├── requirements.txt          # Python 依存ライブラリ
├── pyproject.toml            # Poetry 設定
├── CHANGELOG.md              # 変更履歴
├── ALIGNMENT_GUIDE.md        # アライメント手法の解説
└── Julius_Segmentation_Guide.md  # Julius セットアップガイド
```

**ローカルのみ（Git 管理外）:**

| パス | 内容 |
|------|------|
| `data/raw/` | ユーザーの録音データとテキスト原稿 |
| `data/train/` | 前処理済みデータ・メタデータ |
| `data/generated_audio/` | 生成された音声ファイル |
| `checkpoints/` | 学習チェックポイント (.pt) |
| `models/` | ファインチューニング済みモデル |
| `dictation-kit/` | Julius 辞書キット（2GB+） |

## アライメント手法の比較

| 手法 | 精度 | 速度 | 日本語対応 | セットアップ |
|------|------|------|-----------|------------|
| **Whisper** | ★★★☆☆ | ★★★★☆ | ★★★★☆ | 非常に簡単 |
| **Julius** | ★★★★☆ | ★★★★★ | ★★★★★ | やや複雑 |
| **MFA** | ★★★★★ | ★★★☆☆ | ★★★★☆ | 複雑 |

詳細は [ALIGNMENT_GUIDE.md](ALIGNMENT_GUIDE.md) を参照してください。

## 技術スタック

- **TTS エンジン**: [Coqui TTS](https://github.com/coqui-ai/TTS) / XTTS v2
- **音声アライメント**: OpenAI Whisper / Julius / MFA
- **Web UI**: Streamlit
- **学習フレームワーク**: PyTorch
- **日本語処理**: MeCab, unidic-lite, cutlet
