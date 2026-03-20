#!/usr/bin/env python3
"""
Practical TTS Inference Script using Coqui TTS (XTTS v2)
Supports zero-shot voice cloning with Japanese text.
"""

import os
import argparse
import torch
from TTS.api import TTS
from pathlib import Path

# Automatically agree to Coqui TTS Terms of Service
os.environ["COQUI_TOS_AGREED"] = "1"

def main():
    parser = argparse.ArgumentParser(description='Practical TTS Inference using XTTS v2')
    parser.add_argument('--text', type=str, required=True, help='Japanese text to synthesize')
    parser.add_argument('--speaker_wav', type=str, required=True, help='Path to reference speaker .wav file')
    parser.add_argument('--output', type=str, default='result_tts.wav', help='Output wav file')
    parser.add_argument('--checkpoint_dir', type=str, default=None, help='Path to custom fine-tuned model directory')
    parser.add_argument('--language', type=str, default='ja', help='Language code (default: ja for Japanese)')
    args = parser.parse_args()

    # Check if speaker_wav exists
    if not os.path.exists(args.speaker_wav):
        print(f"Error: Speaker reference file not found: {args.speaker_wav}")
        return

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")

    # Initialize TTS
    try:
        if args.checkpoint_dir:
            print(f"Loading custom fine-tuned model from {args.checkpoint_dir}...")
            # For custom models, we point to the config and use the best_model.pth if found
            config_path = os.path.join(args.checkpoint_dir, "config.json")
            # Look for best_model.pth or the newest checkpoint
            checkpoint_path = os.path.join(args.checkpoint_dir, "best_model.pth")
            if not os.path.exists(checkpoint_path):
                # Fallback to any pth in the dir
                pths = list(Path(args.checkpoint_dir).glob("*.pth"))
                if pths:
                    checkpoint_path = str(pths[-1])
            
            vocab_path = os.path.join(args.checkpoint_dir, "..", "..", "XTTS_v2.0_base_model", "vocab.json")
            if not os.path.exists(vocab_path):
                # Try relative to the script
                vocab_path = str(Path(__file__).parent.parent / "models/custom_tts/XTTS_v2.0_base_model/vocab.json")

            tts = TTS(model_path=args.checkpoint_dir, config_path=config_path, gpu=(device=="cuda"))
        else:
            print(f"Initializing base XTTS v2 model... (This may take a while on first run)")
            tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
    except Exception as e:
        print(f"Error initializing TTS: {e}")
        return

    print(f"Synthesizing: \"{args.text}\"")
    print(f"Reference voice: {args.speaker_wav}")

    # Generate speech
    try:
        tts.tts_to_file(
            text=args.text,
            speaker_wav=args.speaker_wav,
            language=args.language,
            file_path=args.output
        )
        print(f"Success! Saved to {args.output}")
    except Exception as e:
        print(f"Error during synthesis: {e}")

if __name__ == "__main__":
    main()
