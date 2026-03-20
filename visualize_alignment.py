#!/usr/bin/env python3
"""
Alignment Visualization Script
音声とテキストのアライメントを可視化
"""

import os
import sys
import json
import argparse
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

import numpy as np
import librosa
import librosa.display
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # GUIなし環境用


def visualize_alignment(audio_path: str, 
                        metadata_entry: dict, 
                        output_path: str = "alignment_visualization.png"):
    """
    音声とアライメント情報を可視化
    """
    print(f"\nVisualizing: {audio_path}")
    
    # 音声読み込み
    y, sr = librosa.load(audio_path, sr=None)
    duration = len(y) / sr
    
    # スペクトログラム計算
    D = librosa.stft(y)
    S_db = librosa.amplitude_to_db(np.abs(D), ref=np.max)
    
    # プロット設定
    fig, axes = plt.subplots(3, 1, figsize=(16, 10))
    
    # 1. スペクトログラム
    ax1 = axes[0]
    img = librosa.display.specshow(S_db, sr=sr, x_axis='time', y_axis='hz', ax=ax1)
    ax1.set_title('Spectrogram with Word Boundaries', fontsize=14, fontweight='bold')
    fig.colorbar(img, ax=ax1, format='%+2.0f dB')
    
    # 単語境界を描画
    alignment = metadata_entry.get('alignment', {})
    word_timestamps = alignment.get('word_timestamps', [])
    
    if word_timestamps:
        for word_info in word_timestamps:
            start = word_info['start']
            end = word_info['end']
            word = word_info['word']
            
            # 開始位置に線
            ax1.axvline(x=start, color='red', linestyle='--', alpha=0.8, linewidth=2)
            
            # 単語ラベル
            mid_time = (start + end) / 2
            ax1.text(
                mid_time,
                ax1.get_ylim()[1] * 0.95,
                word,
                rotation=0,
                ha='center',
                va='top',
                fontsize=10,
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8)
            )
        
        # 最後の境界線
        if word_timestamps:
            ax1.axvline(x=word_timestamps[-1]['end'], color='red', 
                       linestyle='--', alpha=0.8, linewidth=2)
    
    # 2. メルスペクトログラム
    ax2 = axes[1]
    M = librosa.feature.melspectrogram(y=y, sr=sr)
    M_db = librosa.power_to_db(M, ref=np.max)
    img2 = librosa.display.specshow(M_db, sr=sr, x_axis='time', y_axis='mel', ax=ax2)
    ax2.set_title('Mel Spectrogram', fontsize=14, fontweight='bold')
    fig.colorbar(img2, ax=ax2, format='%+2.0f dB')
    
    if word_timestamps:
        for word_info in word_timestamps:
            ax2.axvline(x=word_info['start'], color='red', linestyle='--', alpha=0.5)
        if word_timestamps:
            ax2.axvline(x=word_timestamps[-1]['end'], color='red', 
                       linestyle='--', alpha=0.5)
    
    # 3. 波形
    ax3 = axes[2]
    times = np.linspace(0, duration, len(y))
    ax3.plot(times, y, color='blue', alpha=0.7, linewidth=0.5)
    ax3.set_title('Waveform with Alignment', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Time (s)', fontsize=12)
    ax3.set_ylabel('Amplitude', fontsize=12)
    ax3.set_xlim(0, duration)
    ax3.grid(True, alpha=0.3)
    
    if word_timestamps:
        colors = plt.cm.Set3(np.linspace(0, 1, len(word_timestamps)))
        
        for i, word_info in enumerate(word_timestamps):
            start = word_info['start']
            end = word_info['end']
            word = word_info['word']
            
            # 単語区間を色付き領域で表示
            ax3.axvspan(start, end, alpha=0.3, color=colors[i])
            
            # 境界線
            ax3.axvline(x=start, color='red', linestyle='--', alpha=0.8, linewidth=1.5)
            
            # 単語ラベル
            mid_time = (start + end) / 2
            ax3.text(
                mid_time,
                ax3.get_ylim()[1] * 0.9,
                word,
                rotation=0,
                ha='center',
                va='top',
                fontsize=11,
                fontweight='bold',
                bbox=dict(boxstyle='round', facecolor='white', 
                         edgecolor=colors[i], alpha=0.9, linewidth=2)
            )
        
        # 最後の境界線
        if word_timestamps:
            ax3.axvline(x=word_timestamps[-1]['end'], color='red', 
                       linestyle='--', alpha=0.8, linewidth=1.5)
    
    # テキスト情報を追加
    text = metadata_entry.get('text', '')
    alignment_method = alignment.get('alignment_method', 'unknown')
    
    fig.suptitle(
        f"Text: {text}\n"
        f"Duration: {duration:.2f}s | Words: {len(word_timestamps)} | "
        f"Alignment: {alignment_method}",
        fontsize=12,
        y=0.995
    )
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"✓ Saved visualization: {output_path}")
    plt.close()


def visualize_dataset(metadata_path: str, 
                     data_dir: str,
                     output_dir: str = "alignment_visualizations",
                     num_samples: int = 5):
    """
    データセット全体のアライメントを可視化
    """
    # メタデータ読み込み
    with open(metadata_path, 'r', encoding='utf-8') as f:
        metadata = json.load(f)
    
    if not metadata:
        print("No metadata found")
        return
    
    # 出力ディレクトリ作成
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # サンプル数を制限
    samples = metadata[:num_samples]
    
    print(f"\n{'='*60}")
    print(f"Visualizing {len(samples)} samples")
    print(f"{'='*60}\n")
    
    for i, entry in enumerate(samples):
        audio_file = Path(data_dir) / entry['audio_file']
        
        if not audio_file.exists():
            print(f"⚠ Audio file not found: {audio_file}")
            continue
        
        output_file = output_path / f"alignment_{i:03d}.png"
        
        try:
            visualize_alignment(str(audio_file), entry, str(output_file))
        except Exception as e:
            print(f"❌ Error visualizing {audio_file}: {e}")
    
    print(f"\n{'='*60}")
    print(f"Visualizations saved to: {output_dir}")
    print(f"{'='*60}\n")


def print_alignment_stats(metadata_path: str):
    """
    アライメント統計を表示
    """
    with open(metadata_path, 'r', encoding='utf-8') as f:
        metadata = json.load(f)
    
    if not metadata:
        print("No metadata found")
        return
    
    print(f"\n{'='*60}")
    print("Alignment Statistics")
    print(f"{'='*60}\n")
    
    total_samples = len(metadata)
    aligned_samples = 0
    total_words = 0
    alignment_methods = {}
    
    for entry in metadata:
        alignment = entry.get('alignment', {})
        word_timestamps = alignment.get('word_timestamps', [])
        method = alignment.get('alignment_method', 'none')
        
        if word_timestamps:
            aligned_samples += 1
            total_words += len(word_timestamps)
        
        alignment_methods[method] = alignment_methods.get(method, 0) + 1
    
    print(f"Total samples: {total_samples}")
    print(f"Aligned samples: {aligned_samples} ({aligned_samples/total_samples*100:.1f}%)")
    print(f"Total aligned words: {total_words}")
    if aligned_samples > 0:
        print(f"Average words per sample: {total_words/aligned_samples:.1f}")
    
    print(f"\nAlignment methods:")
    for method, count in alignment_methods.items():
        print(f"  {method}: {count} ({count/total_samples*100:.1f}%)")
    
    print(f"\n{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(
        description='Visualize audio-text alignment',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Visualize first 5 samples
  python scripts/visualize_alignment.py
  
  # Visualize 10 samples
  python scripts/visualize_alignment.py --num-samples 10
  
  # Show alignment statistics only
  python scripts/visualize_alignment.py --stats-only
  
  # Visualize specific sample
  python scripts/visualize_alignment.py --index 0
        """
    )
    
    parser.add_argument('--metadata', type=str, default='data/train/metadata.json',
                       help='Path to metadata.json')
    parser.add_argument('--data-dir', type=str, default='data/train',
                       help='Data directory')
    parser.add_argument('--output-dir', type=str, default='alignment_visualizations',
                       help='Output directory for visualizations')
    parser.add_argument('--num-samples', type=int, default=5,
                       help='Number of samples to visualize')
    parser.add_argument('--index', type=int, default=None,
                       help='Visualize specific sample index')
    parser.add_argument('--stats-only', action='store_true',
                       help='Only show statistics without visualization')
    
    args = parser.parse_args()
    
    metadata_path = Path(args.metadata)
    
    if not metadata_path.exists():
        print(f"Error: Metadata file not found: {metadata_path}")
        print("Please run data preparation first:")
        print("  python scripts/prepare_data.py --use-whisper")
        sys.exit(1)
    
    # 統計表示
    print_alignment_stats(str(metadata_path))
    
    if args.stats_only:
        return
    
    # 可視化
    if args.index is not None:
        # 特定のインデックスのみ
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        if args.index >= len(metadata):
            print(f"Error: Index {args.index} out of range (max: {len(metadata)-1})")
            sys.exit(1)
        
        entry = metadata[args.index]
        audio_file = Path(args.data_dir) / entry['audio_file']
        output_file = f"alignment_sample_{args.index}.png"
        
        visualize_alignment(str(audio_file), entry, output_file)
    else:
        # 複数サンプル
        visualize_dataset(
            str(metadata_path),
            args.data_dir,
            args.output_dir,
            args.num_samples
        )


if __name__ == '__main__':
    main()
