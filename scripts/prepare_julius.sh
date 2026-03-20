#!/bin/bash

# Julius Data Preparation Script
# このスクリプトは音声データを16kHz/mono/s16形式に変換し、テキストファイルを準備します。

set -e

# プロジェクトルートからの相対パス
RAW_DIR="./data/raw"
SEG_KIT_DIR="./segmentation-kit"
WAV_OUT_DIR="$SEG_KIT_DIR/wav"
TXT_OUT_DIR="$SEG_KIT_DIR/txt"

# 必要なディレクトリの作成
echo "Preparing directories..."
mkdir -p "$WAV_OUT_DIR"
mkdir -p "$TXT_OUT_DIR"
mkdir -p "$SEG_KIT_DIR/lab"

# ffmpeg のチェック
if ! command -v ffmpeg &> /dev/null; then
    echo "Error: ffmpeg is not installed. Please install it with 'sudo apt install ffmpeg'."
    exit 1
fi

# 変換と配置の実行
echo "Converting audio files from $RAW_DIR..."
count=0
for f in "$RAW_DIR"/*.wav; do
  # Glob がヒットしなかった場合の処理
  [ -e "$f" ] || { echo "No .wav files found in $RAW_DIR"; break; }
  base=$(basename "$f" .wav)
  
  # 音声の変換 (16kHz / mono / s16)
  ffmpeg -i "$f" -ar 16000 -ac 1 -sample_fmt s16 "$WAV_OUT_DIR/${base}.wav" -y -loglevel error
  
  # テキストを txt ディレクトリにコピー（ひらがなである必要があります）
  if [ -f "$RAW_DIR/${base}.txt" ]; then
    cp "$RAW_DIR/${base}.txt" "$TXT_OUT_DIR/${base}.txt"
    # segment_julius.pl が期待するように wav ディレクトリにもコピー
    cp "$RAW_DIR/${base}.txt" "$WAV_OUT_DIR/${base}.txt"
  fi
  
  ((count++))
  echo -ne "Processed $count files...\r"
done

echo -e "\nSuccessfully processed $count files."
echo "Audio saved to: $WAV_OUT_DIR"
echo "Text saved to: $TXT_OUT_DIR"
echo "Next step: Run 'perl segment_julius.pl $WAV_OUT_DIR' inside $SEG_KIT_DIR"
