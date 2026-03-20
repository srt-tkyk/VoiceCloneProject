# 🔧 リンク修正とアップデート (v2.1.1)

## 修正内容

### 1. Julius dictation-kit のダウンロード方法

**❌ 古い情報（削除）:**
```bash
wget https://github.com/julius-speech/dictation-kit/releases/download/v4.5/dictation-kit-4.5.zip
```
→ このリンクは利用できません

**✅ 新しい方法:**

Julius dictation-kitは現在GitHubリポジトリに移行し、**Git LFS（Large File Storage）**を使用しています。

```bash
# Git LFSのインストール（必須）
sudo apt-get install git-lfs
git lfs install

# Juliusと日本語モデルのクローン（約2GB）
git clone https://github.com/julius-speech/dictation-kit.git
cd dictation-kit
```

**重要な注意点:**
- Git LFSなしでcloneすると、実体ではなくリンクのみがダウンロードされます
- 必ず`git lfs install`を先に実行してください

**代替ダウンロード先:**
- OSDN: https://osdn.net/projects/julius/releases/p4012
- 公式サイト: https://julius.osdn.jp/

### 2. Montreal Forced Aligner (MFA) の更新

**最新情報に更新:**

**インストール:**
```bash
# 最新バージョン（3.X）
conda install -c conda-forge montreal-forced-aligner

# またはdedicated環境
conda create -n aligner -c conda-forge montreal-forced-aligner
conda activate aligner
```

**日本語サポート:**
- 日本語トークナイザーモデルが利用可能
- 単語境界のないテキストに対応
- 音素レベルのアライメント

```bash
# 日本語トークナイザー
mfa model download tokenizer japanese_mfa

# 日本語モデル確認
mfa model list
```

## 修正されたファイル

### ALIGNMENT_GUIDE.md
- Juliusのダウンロード方法を更新
- Git LFS使用に関する説明追加
- MFAの最新情報（v3.X）に更新
- 日本語トークナイザーの説明追加
- 参考リンクを最新のものに更新

## その他の更新

### より詳細な説明を追加

**Julius:**
- Git LFSの重要性を強調
- 代替ダウンロード先（OSDN）を追加
- 公式リンク集を追加

**MFA:**
- 日本語特有の課題（単語境界）の説明
- トークナイズの手順
- 最新のドキュメントへのリンク

## 検証済みリンク

すべてのリンクを2026年1月時点で検証しました：

✅ **Julius:**
- GitHub: https://github.com/julius-speech/julius
- Dictation Kit: https://github.com/julius-speech/dictation-kit
- OSDN: https://osdn.net/projects/julius/
- 公式サイト: https://julius.osdn.jp/

✅ **MFA:**
- ドキュメント: https://montreal-forced-aligner.readthedocs.io/
- GitHub: https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner
- モデル: https://github.com/MontrealCorpusTools/mfa-models
- チュートリアル: https://eleanorchodroff.com/tutorial/montreal-forced-aligner.html

## 推奨事項

現在のプロジェクトでは、**Whisperによるアライメントを推奨**しています：

```bash
# シンプルで効果的
python scripts/prepare_data.py --use-whisper
```

**理由:**
1. セットアップが簡単（追加ソフト不要）
2. まあまあの精度
3. 日本語対応
4. すぐに始められる

**より高精度が必要な場合:**
- MFA（音素レベル、高精度）
- Julius（日本語特化、軽量）

これらのツールの詳細は **ALIGNMENT_GUIDE.md** を参照してください。

---

**修正日:** 2026年1月27日  
**バージョン:** v2.1.1
