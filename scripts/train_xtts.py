#!/usr/bin/env python3
"""
Robust XTTS v2 Fine-tuning Script
Automatically handles model setup, dataset conversion, and training.
"""

import os
import json
import argparse
import torch
import gc
from pathlib import Path
from trainer import Trainer, TrainerArgs

from TTS.config.shared_configs import BaseDatasetConfig
from TTS.tts.datasets import load_tts_samples
from TTS.tts.layers.xtts.trainer.gpt_trainer import GPTArgs, GPTTrainer, GPTTrainerConfig
from TTS.tts.models.xtts import XttsAudioConfig
from TTS.utils.manage import ModelManager

def prepare_dataset(metadata_path, output_csv):
    """Converts metadata.json to Coqui-TTS CSV format."""
    with open(metadata_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    rows = ["audio_file|text|speaker_name"]
    root = Path(__file__).parent.parent
    
    for entry in data:
        wav_path = str(root / "data/train" / entry['audio_file'])
        text = entry['text']
        speaker = entry.get('speaker', 'target_speaker')
        # LJS format: audio_file|text|speaker_name
        rows.append(f"{wav_path}|{text}|{speaker}")
    
    with open(output_csv, 'w', encoding='utf-8') as f:
        f.write("\n".join(rows))
    
    print(f"Dataset CSV created: {output_csv}")

def train_gpt(language, num_epochs, batch_size, train_csv, output_path):
    # Setup Paths
    OUT_PATH = os.path.join(output_path, "run", "training")
    CHECKPOINTS_OUT_PATH = os.path.join(output_path, "XTTS_v2.0_base_model")
    os.makedirs(CHECKPOINTS_OUT_PATH, exist_ok=True)

    # Base Model Links
    DVAE_CHECKPOINT_LINK = "https://huggingface.co/coqui/XTTS-v2/resolve/main/dvae.pth"
    MEL_NORM_LINK = "https://huggingface.co/coqui/XTTS-v2/resolve/main/mel_stats.pth"
    TOKENIZER_FILE_LINK = "https://huggingface.co/coqui/XTTS-v2/resolve/main/vocab.json"
    XTTS_CHECKPOINT_LINK = "https://huggingface.co/coqui/XTTS-v2/resolve/main/model.pth"
    XTTS_CONFIG_LINK = "https://huggingface.co/coqui/XTTS-v2/resolve/main/config.json"

    # Local Paths
    DVAE_CHECKPOINT = os.path.join(CHECKPOINTS_OUT_PATH, "dvae.pth")
    MEL_NORM_FILE = os.path.join(CHECKPOINTS_OUT_PATH, "mel_stats.pth")
    TOKENIZER_FILE = os.path.join(CHECKPOINTS_OUT_PATH, "vocab.json")
    XTTS_CHECKPOINT = os.path.join(CHECKPOINTS_OUT_PATH, "model.pth")

    # Download if missing
    if not all(os.path.isfile(f) for f in [DVAE_CHECKPOINT, MEL_NORM_FILE, TOKENIZER_FILE, XTTS_CHECKPOINT]):
        print(" > Downloading base model files from HuggingFace...")
        ModelManager._download_model_files(
            [DVAE_CHECKPOINT_LINK, MEL_NORM_LINK, TOKENIZER_FILE_LINK, XTTS_CHECKPOINT_LINK, XTTS_CONFIG_LINK], 
            CHECKPOINTS_OUT_PATH, 
            progress_bar=True
        )

    # Dataset Config
    config_dataset = BaseDatasetConfig(
        formatter="coqui",
        dataset_name="custom_dataset",
        path=os.path.dirname(train_csv),
        meta_file_train=train_csv,
        language=language,
    )

    # Model Config
    model_args = GPTArgs(
        max_conditioning_length=132300, 
        min_conditioning_length=22050, # Lowered to 1 second for small samples
        debug_loading_failures=False,
        max_wav_length=441000, # Increased max length (20s)
        max_text_length=400,
        mel_norm_file=MEL_NORM_FILE,
        dvae_checkpoint=DVAE_CHECKPOINT,
        xtts_checkpoint=XTTS_CHECKPOINT,
        tokenizer_file=TOKENIZER_FILE,
        gpt_num_audio_tokens=1026,
        gpt_start_audio_token=1024,
        gpt_stop_audio_token=1025,
        gpt_use_masking_gt_prompt_approach=True,
        gpt_use_perceiver_resampler=True,
    )
    
    audio_config = XttsAudioConfig(sample_rate=22050, dvae_sample_rate=22050, output_sample_rate=24000)
    
    config = GPTTrainerConfig(
        epochs=num_epochs,
        output_path=OUT_PATH,
        model_args=model_args,
        run_name="run_01",
        project_name="CustomVoiceClone",
        audio=audio_config,
        batch_size=batch_size,
        batch_group_size=4,   # Reduced for small dataset
        num_loader_workers=2, # Reduced workers
        eval_split_max_size=256,
        eval_split_size=0,    # Disable internal split
        print_step=1,
        plot_step=10,
        log_model_step=10,
        save_step=100,
        save_n_checkpoints=1,
        save_checkpoints=True,
        optimizer="AdamW",
        optimizer_params={"betas": [0.9, 0.96], "eps": 1e-8, "weight_decay": 1e-2},
        lr=5e-06,
        lr_scheduler="MultiStepLR",
        lr_scheduler_params={"milestones": [10000, 50000], "gamma": 0.5},
    )

    # Init Model
    print(" > Initializing Model...")
    model = GPTTrainer.init_from_config(config)

    # Load Samples
    print(" > Loading Dataset Samples...")
    # Load all samples without splitting
    train_samples, _ = load_tts_samples(
        [config_dataset],
        eval_split=False
    )
    # Use the same samples for evaluation to avoid empty loader error
    eval_samples = train_samples 

    # Init Trainer
    print(" > Starting Trainer...")
    trainer = Trainer(
        TrainerArgs(
            restore_path=None,
            skip_train_epoch=False,
            start_with_eval=False,
            grad_accum_steps=1,
        ),
        config,
        output_path=OUT_PATH,
        model=model,
        train_samples=train_samples,
        eval_samples=eval_samples,
    )
    trainer.fit()

    print(f"Success! Model saved in: {OUT_PATH}")

def main():
    parser = argparse.ArgumentParser(description='Fine-tune XTTS v2')
    parser.add_argument('--epochs', type=int, default=10, help='Number of epochs')
    parser.add_argument('--batch_size', type=int, default=2, help='Batch size')
    parser.add_argument('--language', type=str, default='ja', help='Language code')
    args = parser.parse_args()

    root_dir = Path(__file__).parent.parent
    metadata_path = root_dir / "data/train/metadata.json"
    train_csv = root_dir / "data/train/dataset_coqui.csv"
    output_dir = root_dir / "models/custom_tts"

    if not metadata_path.exists():
        print(f"Error: {metadata_path} not found.")
        return

    prepare_dataset(metadata_path, train_csv)
    train_gpt(args.language, args.epochs, args.batch_size, str(train_csv), str(output_dir))

if __name__ == "__main__":
    main()
