# 🎙️ Julius Segmentation-kit 活用ガイド

このガイドでは、**Julius Segmentation-kit** を使用して音声とテキストから音素レベルのアライメント情報を取得し、VoiceCloneProject（GPT-SoVITS）の学習・推論に活用する具体的な手順を解説します。

---

## 📌 なぜ Julius Segmentation-kit なのか？

- **音素レベルの正確さ**: Whisper（単語単位）よりも細かい「音素（k, o, n, n, i, ch, i...）」単位で時間を特定できます。
- **学習効率の向上**: 音声と音素が正確に紐付くことで、モデルは「どの発音にどの時間がかかるか」をより早く学習します。
- **SSH環境でも動作**: マイク入力を必要とせず、既存の音声ファイルを一括処理できます。

---

## 1️⃣ セットアップ

ユーザー環境には既に `dictation-kit` があることを前提としています。

```bash
# プロジェクトルートに移動
cd /home/t.shirota/workspace/VoiceCloneProject

# Segmentation-kit のクローン
git clone https://github.com/julius-speech/segmentation-kit.git
cd segmentation-kit

# 準備：必要なディレクトリを作成
mkdir -p wav txt lab
```

---

## 2️⃣ データの準備

Julius は **16bit / 16kHz / モノラル** の WAV 形式を要求します。

### 音声とテキストの配置
まず、元となるファイルを配置します。ディレクトリがない場合は作成してください。

```bash
# プロジェクトルートに data/raw ディレクトリを作成
mkdir -p ../data/raw
```

ここに、あなたの音声ファイル（.wav）とテキストファイル（.txt）を配置してください。
- 音声: `../data/raw/recording_01.wav`
- テキスト: `../data/raw/recording_01.txt`

### ffmpeg による一括変換（推奨）
Julius は特定のフォーマットを必要とするため、`ffmpeg` を使用した変換が最も確実です。

**ffmpeg がインストールされていない場合:**
```bash
sudo apt update && sudo apt install ffmpeg -y
```

### 自動変換スクリプトの実行

`scripts/prepare_julius.sh` を実行して、音声を Julius 推奨形式（16kHz / mono / s16）に一括変換し、テキストファイルを配置します。

```bash
# プロジェクトルートで実行
bash scripts/prepare_julius.sh
```

このスクリプトは以下の処理を自動で行います：
1. `segmentation-kit/wav`, `segmentation-kit/txt`, `segmentation-kit/lab` ディレクトリの作成
2. `data/raw/*.wav` を 16kHz モノラルに変換して `segmentation-kit/wav/` に保存
3. 対応する `.txt` ファイルを適切な場所へコピー

---

## 3️⃣ 強制アライメントの実行

`segment_julius.pl` を実行して、`.lab` ファイル（タイムスタンプ）を生成します。
（内部で `julius` コマンドと `segmentation-kit/models/` 内のモデルを使用するように設定済みです）

### 実行手順
処理したいファイルが入っているディレクトリを指定します（デフォルトは `wav` です）。

```bash
### 実行手順

**重要：** `segment_julius.pl` は `segmentation-kit` ディレクトリ内で実行する必要があります（内部でモデルへの相対パスを使用しているため）。

```bash
# segmentation-kit ディレクトリに移動してから実行
cd segmentation-kit
perl segment_julius.pl wav
```

### 出力ファイルの確認
実行すると、**入力ディレクトリ（例: wav/）内**に以下が生成されます：
- `*.lab`: 音素アライメント結果（これが目的のファイルです）
- `*.log`: 実行ログ
- `*.dfa` / `*.dict`: 一時ファイル（自動で削除される設定ですが、残る場合もあります）


---

## 4️⃣ 学習用メタデータの作成 (metadata_julius.json)

```bash
# Poetry環境で実行
poetry run python prepare_julius_metadata.py
```

Julius が出力した `.lab` ファイルを AI が読み取れる形式に変換します。
以下の Python スクリプトをプロジェクトルートに `prepare_julius_metadata.py` として作成してください。

```python
import os
import json

def convert():
    lab_dir = 'segmentation-kit/lab'
    wav_dir = 'segmentation-kit/wav'
    output = 'data/train/metadata_julius.json'
    
    metadata = []
    for f in os.listdir(lab_dir):
        if not f.endswith('.lab'): continue
        base = f.replace('.lab', '')
        
        # .lab 読み込み (開始 / 終了 / 音素)
        phones = []
        with open(os.path.join(lab_dir, f)) as lab:
            for line in lab:
                s, e, p = line.split()
                phones.append({
                    "phone": p,
                    "start": int(s) / 10000000.0,
                    "end": int(e) / 10000000.0
                })
        
        metadata.append({
            "audio_file": f"wavs/{base}.wav",
            "text": open(os.path.join('segmentation-kit/txt', f"{base}.txt")).read().strip(),
            "duration": phones[-1]["end"],
            "alignment": { "method": "julius", "phonemes": phones }
        })

    os.makedirs(os.path.dirname(output), exist_ok=True)
    with open(output, 'w', encoding='utf-8') as j:
        json.dump(metadata, j, ensure_ascii=False, indent=2)
    print(f"Saved: {output}")

if __name__ == "__main__":
    convert()
```

---

## 5️⃣ 学習の実行

作成したメタデータを使用して学習を開始します。

```bash
# Poetry環境で実行
poetry run python scripts/train.py --config config.yaml --metadata data/train/metadata_julius.json
```

---

## 6️⃣ 推論の実行 (Inference)

学習が完了したら、生成された `.pt` ファイルを使用して、任意のテキストから音声を生成（推論）できます。

### 推論のコマンド
以下のコマンドで、テキストを入力して音声ファイルを生成します。

```bash
# checkpoint_path は学習で保存されたパスを指定してください
poetry run python scripts/inference.py \
  --checkpoint checkpoints/checkpoint_epoch_50.pt \
  --text "こんにちは、お元気ですか？" \
  --output result.wav
```

### パラメータ
- `--checkpoint`: 学習済みのモデルファイル（`.pt`）のパス。
- `--text`: 音声に変換したい日本語テキスト。
- `--output`: 出力される音声ファイルの保存先（デフォルトは `output.wav`）。

### 推論のポイント
1. **ポーズの制御**: 学習時に正確なアライメント情報を使用しているため、読点（、）や区切りでの自然な間が反映されます。
2. **感情の再現**: データセットに特定の感情が含まれている場合、その特徴を再現しやすくなります。

## 7️⃣ 学習（Fine-tuning）の実行

録音したデータセットを使って、あなた専用の学習済みAIを作成します。

### ステップ1: データの準備
```bash
poetry run python scripts/tts_train.py
```

### ステップ2: 学習の開始
```bash
poetry run python scripts/train_xtts.py --epochs 10 --batch_size 1
```

---

## 8️⃣ 学習済みモデルによる推論

学習が完了したら、生成されたチェックポイントを指定して推論を行います。

### 実行コマンド
```bash
# checkpoint_dir は models/custom_tts/run/training/ 内の最新のディレクトリを指定してください
poetry run python scripts/tts_inference.py \
  --text "学習済みのモデルで話しています。認識できていますか？" \
  --speaker_wav data/raw/260128_0028.wav \
  --checkpoint_dir models/custom_tts/run/training/run_01-January-29-2026_05+29PM-0000000/ \
  --output final_trained_result.wav
```

### 特徴
- **本人らしさの向上**: ゼロショットよりも声の再現度が向上します。
- **発音の安定**: 日本語データセットに基づいた正確な発音が期待できます。

---

### 💡 困ったときは
- **.lab ファイルが空の場合**: 音声が長すぎるか、テキストが音声と一致していない可能性があります。
- **ffmpeg エラー**: `sudo apt install ffmpeg` を確認してください。
