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