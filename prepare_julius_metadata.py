#!/usr/bin/env python3
"""
GPT-SoVITS Data Preparation Script
音声データの前処理、書き起こし、データセット作成
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Tuple
import warnings
warnings.filterwarnings('ignore')

import torch
import torchaudio
import librosa
import soundfile as sf
import numpy as np
from tqdm import tqdm

# Whisper for transcription
try:
    import whisper
except ImportError:
    print("Installing openai-whisper...")
    os.system("pip install openai-whisper")
    import whisper

# Montreal Forced Aligner (MFA) for alignment
try:
    from praatio import textgrid
except ImportError:
    print("Installing praatio for TextGrid support...")
    os.system("pip install praatio --break-system-packages")
    from praatio import textgrid


class DataPreparator:
    """音声データの準備と前処理を行うクラス"""
    
    def __init__(self, 
                 raw_data_dir: str = "data/raw",
                 processed_dir: str = "data/processed",
                 train_dir: str = "data/train",
                 sample_rate: int = 32000,
                 max_duration: float = 30.0,
                 min_duration: float = 2.0,
                 use_whisper: bool = False,
                 text_dir: str = None):
        
        self.raw_data_dir = Path(raw_data_dir)
        self.processed_dir = Path(processed_dir)
        self.train_dir = Path(train_dir)
        self.sample_rate = sample_rate
        self.max_duration = max_duration
        self.min_duration = min_duration
        self.use_whisper = use_whisper
        self.text_dir = Path(text_dir) if text_dir else None
        
        # ディレクトリ作成
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.train_dir.mkdir(parents=True, exist_ok=True)
        (self.train_dir / "wavs").mkdir(exist_ok=True)
        
        # Whisperモデルのロード (use_whisperがTrueの場合のみ)
        self.whisper_model = None
        if self.use_whisper:
            print("Loading Whisper model for transcription...")
            try:
                self.whisper_model = whisper.load_model("large")
            except:
                print("Failed to load Whisper. Installing...")
                os.system("pip install openai-whisper --break-system-packages")
                self.whisper_model = whisper.load_model("large")
        else:
            print("Whisper disabled. Will use provided text files.")
        
    def find_audio_files(self) -> List[Path]:
        """音声ファイルを検索"""
        audio_extensions = ['.wav', '.mp3', '.m4a', '.flac', '.ogg', '.opus']
        audio_files = []
        
        for ext in audio_extensions:
            audio_files.extend(self.raw_data_dir.glob(f'**/*{ext}'))
        
        print(f"Found {len(audio_files)} audio files")
        return sorted(audio_files)
    
    def resample_audio(self, audio_path: Path, output_path: Path) -> bool:
        """音声をリサンプリング"""
        try:
            # 音声読み込み
            audio, sr = librosa.load(audio_path, sr=None)
            
            # リサンプリング
            if sr != self.sample_rate:
                audio = librosa.resample(audio, orig_sr=sr, target_sr=self.sample_rate)
            
            # 正規化
            audio = audio / np.max(np.abs(audio)) * 0.95
            
            # 保存
            sf.write(output_path, audio, self.sample_rate)
            return True
            
        except Exception as e:
            print(f"Error resampling {audio_path}: {e}")
            return False
    
    def split_long_audio(self, audio: np.ndarray, sr: int) -> List[np.ndarray]:
        """長い音声を分割"""
        duration = len(audio) / sr
        
        if duration <= self.max_duration:
            return [audio]
        
        # 無音区間で分割
        intervals = librosa.effects.split(audio, top_db=30)
        
        segments = []
        current_segment = []
        current_duration = 0
        
        for interval in intervals:
            start, end = interval
            segment = audio[start:end]
            segment_duration = len(segment) / sr
            
            if current_duration + segment_duration <= self.max_duration:
                current_segment.append(segment)
                current_duration += segment_duration
            else:
                if current_segment:
                    segments.append(np.concatenate(current_segment))
                current_segment = [segment]
                current_duration = segment_duration
        
        if current_segment:
            segments.append(np.concatenate(current_segment))
        
        return segments
    
    def transcribe_audio(self, audio_path: Path) -> str:
        """Whisperで音声を書き起こし"""
        if not self.use_whisper or self.whisper_model is None:
            return ""
        
        try:
            result = self.whisper_model.transcribe(
                str(audio_path),
                language='ja',
                task='transcribe',
                verbose=False
            )
            return result['text'].strip()
        except Exception as e:
            print(f"Transcription error for {audio_path}: {e}")
            return ""
    
    def get_alignment(self, audio_path: Path, text: str) -> dict:
        """
        音声とテキストのアライメントを取得
        Whisperのword_timestamps機能を使用
        """
        if not self.use_whisper or self.whisper_model is None:
            # Whisperがない場合は、全体の長さのみ返す
            audio, sr = librosa.load(audio_path, sr=self.sample_rate)
            duration = len(audio) / sr
            return {
                'text': text,
                'duration': duration,
                'word_timestamps': [],
                'alignment_method': 'none'
            }
        
        try:
            # Whisperでword-level timestampsを取得
            result = self.whisper_model.transcribe(
                str(audio_path),
                language='ja',
                task='transcribe',
                word_timestamps=True,  # 重要: 単語レベルのタイムスタンプ
                verbose=False
            )
            
            # word-level timestampsを抽出
            word_timestamps = []
            if 'segments' in result:
                for segment in result['segments']:
                    if 'words' in segment:
                        for word_info in segment['words']:
                            word_timestamps.append({
                                'word': word_info.get('word', '').strip(),
                                'start': word_info.get('start', 0.0),
                                'end': word_info.get('end', 0.0)
                            })
            
            return {
                'text': text,
                'duration': result.get('duration', 0.0),
                'word_timestamps': word_timestamps,
                'alignment_method': 'whisper'
            }
            
        except Exception as e:
            print(f"Alignment error for {audio_path}: {e}")
            # フォールバック: 全体の長さのみ
            audio, sr = librosa.load(audio_path, sr=self.sample_rate)
            duration = len(audio) / sr
            return {
                'text': text,
                'duration': duration,
                'word_timestamps': [],
                'alignment_method': 'fallback'
            }
    
    def find_text_file(self, audio_path: Path) -> str:
        """音声ファイルに対応するテキストファイルを探す"""
        # 複数のパターンで探索
        base_name = audio_path.stem  # 拡張子なしのファイル名
        
        # パターン1: 同じディレクトリの.txtファイル
        txt_path = audio_path.parent / f"{base_name}.txt"
        if txt_path.exists():
            with open(txt_path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        
        # パターン2: text_dirで指定されたディレクトリ
        if self.text_dir and self.text_dir.exists():
            txt_path = self.text_dir / f"{base_name}.txt"
            if txt_path.exists():
                with open(txt_path, 'r', encoding='utf-8') as f:
                    return f.read().strip()
        
        # パターン3: data/raw/texts/ ディレクトリ
        texts_dir = self.raw_data_dir / "texts"
        if texts_dir.exists():
            txt_path = texts_dir / f"{base_name}.txt"
            if txt_path.exists():
                with open(txt_path, 'r', encoding='utf-8') as f:
                    return f.read().strip()
        
        return ""
    
    def get_transcription(self, audio_path: Path, output_path: Path = None) -> str:
        """テキストを取得 (テキストファイル優先、なければWhisper)"""
        # まずテキストファイルを探す
        text = self.find_text_file(audio_path)
        
        if text:
            print(f"✓ Using text file for {audio_path.name}")
            return text
        
        # テキストファイルがない場合
        if self.use_whisper and self.whisper_model is not None:
            print(f"⚠ No text file found for {audio_path.name}, using Whisper...")
            if output_path:
                return self.transcribe_audio(output_path)
            else:
                return self.transcribe_audio(audio_path)
        else:
            print(f"❌ No text file found for {audio_path.name} and Whisper is disabled")
            return ""
    
    def process_all_data(self):
        """全データを処理"""
        audio_files = self.find_audio_files()
        
        if not audio_files:
            print(f"No audio files found in {self.raw_data_dir}")
            print("Please place your audio files (.wav, .mp3, etc.) in data/raw/")
            return
        
        dataset = []
        file_counter = 0
        
        print("\nProcessing audio files...")
        for audio_file in tqdm(audio_files):
            # 音声読み込み
            audio, sr = librosa.load(audio_file, sr=self.sample_rate)
            duration = len(audio) / sr
            
            # 長さチェック
            if duration < self.min_duration:
                print(f"Skipping {audio_file.name}: too short ({duration:.2f}s)")
                continue
            
            # 長い音声を分割
            segments = self.split_long_audio(audio, sr)
            
            for i, segment in enumerate(segments):
                segment_duration = len(segment) / sr
                
                if segment_duration < self.min_duration:
                    continue
                
                # ファイル名生成
                output_filename = f"audio_{file_counter:05d}.wav"
                output_path = self.train_dir / "wavs" / output_filename
                
                # 音声保存
                sf.write(output_path, segment, self.sample_rate)
                
                # テキスト取得 (テキストファイル優先、なければWhisper)
                print(f"\nGetting text for {output_filename}...")
                transcription = self.get_transcription(audio_file, output_path)
                
                if transcription:
                    # アライメント取得
                    print(f"Getting alignment for {output_filename}...")
                    alignment = self.get_alignment(output_path, transcription)
                    
                    dataset.append({
                        'audio_file': f"wavs/{output_filename}",
                        'text': transcription,
                        'duration': segment_duration,
                        'speaker': 'target_speaker',
                        'alignment': alignment  # アライメント情報を追加
                    })
                    print(f"Text: {transcription}")
                    if alignment['word_timestamps']:
                        print(f"Alignment: {len(alignment['word_timestamps'])} words aligned")
                    file_counter += 1
                else:
                    # 書き起こし失敗時はファイル削除
                    output_path.unlink()
        
        # メタデータ保存
        metadata_path = self.train_dir / "metadata.json"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(dataset, f, ensure_ascii=False, indent=2)
        
        # フィルリスト作成(GPT-SoVITS形式)
        filelist_path = self.train_dir / "filelist.txt"
        with open(filelist_path, 'w', encoding='utf-8') as f:
            for item in dataset:
                f.write(f"{item['audio_file']}|target_speaker|ja|{item['text']}\n")
        
        print(f"\n{'='*60}")
        print(f"Data preparation complete!")
        print(f"Total segments: {len(dataset)}")
        print(f"Total duration: {sum(item['duration'] for item in dataset):.2f} seconds")
        print(f"Average duration: {np.mean([item['duration'] for item in dataset]):.2f} seconds")
        print(f"\nFiles saved to: {self.train_dir}")
        print(f"Metadata: {metadata_path}")
        print(f"Filelist: {filelist_path}")
        print(f"{'='*60}\n")
        
        return dataset


def main():
    parser = argparse.ArgumentParser(description='Prepare voice data for GPT-SoVITS training')
    parser.add_argument('--raw-dir', type=str, default='data/raw',
                       help='Directory containing raw audio files')
    parser.add_argument('--train-dir', type=str, default='data/train',
                       help='Output directory for training data')
    parser.add_argument('--sample-rate', type=int, default=32000,
                       help='Target sample rate (default: 32000)')
    parser.add_argument('--max-duration', type=float, default=30.0,
                       help='Maximum audio segment duration in seconds')
    parser.add_argument('--min-duration', type=float, default=2.0,
                       help='Minimum audio segment duration in seconds')
    parser.add_argument('--use-whisper', action='store_true',
                       help='Use Whisper for automatic transcription (if no text files found)')
    parser.add_argument('--text-dir', type=str, default=None,
                       help='Directory containing text files (optional)')
    
    args = parser.parse_args()
    
    print("="*60)
    print("GPT-SoVITS Data Preparation")
    print("="*60)
    print(f"Raw data directory: {args.raw_dir}")
    print(f"Training data directory: {args.train_dir}")
    print(f"Sample rate: {args.sample_rate} Hz")
    print(f"Duration range: {args.min_duration}s - {args.max_duration}s")
    print(f"Whisper mode: {'Enabled' if args.use_whisper else 'Disabled (using text files)'}")
    if args.text_dir:
        print(f"Text directory: {args.text_dir}")
    print("="*60)
    
    preparator = DataPreparator(
        raw_data_dir=args.raw_dir,
        train_dir=args.train_dir,
        sample_rate=args.sample_rate,
        max_duration=args.max_duration,
        min_duration=args.min_duration,
        use_whisper=args.use_whisper,
        text_dir=args.text_dir
    )
    
    preparator.process_all_data()
    
    print("\nNext step: Run training script")
    print("  python scripts/train.py")


if __name__ == '__main__':
    main()
