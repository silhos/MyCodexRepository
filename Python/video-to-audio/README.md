# Videos to Music ｜ 影片轉音樂

Windows 11 的 MP4 批次轉檔工具。將第一條音軌轉為 320 kbps MP3，擷取第 1 秒的畫面作為內嵌封面。輸出前由 FFprobe 檢查位元率及封面。若影片太短或缺少音軌，請查看失敗詳情。

## 首次啟動

在這個目錄開啟 PowerShell。使用 Python 3.11 和支援 libmp3lame 的 FFmpeg，確認 FFmpeg 與 FFprobe 都在 PATH。已有符合 requirements.txt 的 .venv 時，可略過建立環境與安裝步驟。

```powershell
Get-Command ffmpeg.exe, ffprobe.exe
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe icon.py
.\.venv\Scripts\python.exe main.py
```

之後只需執行最後一行。介面使用 PySide6，文字與樣式分別在 zh.json 和 styles.qss。

## 轉換影片

1. 將 MP4 拖入視窗或按「瀏覽檔案」。啟動時也會載入 input 資料夾中的 MP4。
2. 按「開始轉換」，最多同時處理四部影片。失敗後可修正來源再重試。
3. 在 output 找到同名 MP3。重名時會加上 (1)、(2) 等編號，保留既有檔案。

若要直接批次處理 input，執行 `.\convert.bat`（使用 PATH 中的 Python）或 `.\.venv\Scripts\python.exe convert.py`。兩種介面共用 convert.py。

## 測試與打包

先在 input 放入一部超過 1 秒、含音軌的短 MP4。測試使用暫存副本，涵蓋拖放、並行、同名輸出、失敗重試及清單操作。

```powershell
.\.venv\Scripts\python.exe test_gui.py
```

執行 `.\build.ps1` 會重新產生圖示，並用 PyInstaller 將 GUI、資源、FFmpeg 和 FFprobe 打包至 `dist\Videos to Music`。移動程式時請複製整個目錄。該目錄可能包含個人輸入與輸出，分享前請先檢查。
