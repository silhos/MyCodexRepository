# MyCodexRepository
From GPT Codex

Windows 11 個人工具集。每個專案使用獨立資料夾，以下連結包含預留目錄。

## 目錄索引

| 目錄 | 用途 |
| --- | --- |
| [Python/rename-keeper](Python/rename-keeper/) | 檔案批次重新命名 |
| [Python/merge-cover](Python/merge-cover/) | 媒體封面嵌入 |
| [Python/video-to-audio](Python/video-to-audio/) | [Videos to Music](Python/video-to-audio/README.md) · MP4 轉 320 kbps MP3，含 GUI 與自動封面 |
| [Python/whisper-transcribe](Python/whisper-transcribe/) | Whisper 語音轉文字 |
| [PowerShell](PowerShell/) | PowerShell 腳本 |
| [Batch](Batch/) | Windows 批次檔 |
| [Experiments](Experiments/) | 實驗性專案 |

## 新增專案

1. 依主要用途選擇分類，以小寫英文和連字號命名專案資料夾。搭配 Python 使用的啟動批次檔放在同一個專案內。
2. 加入程式後可移除該目錄的 `.gitkeep`。在專案 README 記錄執行環境、相依套件、啟動指令及輸入輸出位置。
3. 將個人素材及產出放在專案內的 `input/` 和 `output/`。敏感設定留在本機，範例檔只使用假資料。
4. 更新目錄索引。提交前用 `git status --short` 和 `git diff --cached` 檢查檔案與內容。

維護規範請參閱 [AGENTS.md](AGENTS.md)，忽略規則請參閱 [.gitignore](.gitignore)。
