# Frame Studio V0.1

本地 Windows 包框模板編輯器核心版。

## 已完成功能

- 匯入 PNG 透明包框
- 自動偵測最大透明區域
- 未偵測到透明區域時，詢問是否建立中央影片區
- 匯入 MP4 / MOV 作為預覽影片
- 滑鼠左鍵拖動影片
- 滾輪縮放影片
- 影片以 Cover（填滿裁切）方式顯示
- 保存模板 JSON
- 固定支援三種畫布：
  - 720 × 1280（豎版）
  - 1080 × 1080（方版）
  - 1280 × 720（橫版）

## 尚未加入

- FFmpeg 實際輸出
- 批量資料夾處理
- 進度條
- EXE 打包
- 授權控制

## Windows 執行方法

1. 安裝 Python 3.11（64-bit）。
2. 在本資料夾打開 PowerShell。
3. 執行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## 操作

1. 選擇輸出尺寸。
2. 匯入 PNG 包框。
3. 匯入 MP4 或 MOV 作為預覽。
4. 在畫布上拖動影片；滾輪縮放。
5. 點擊「重設到偵測區域」可回到自動位置。
6. 點擊「保存模板」輸入名稱，模板會存到 `templates`。

## 說明

V0.1 使用 Qt Multimedia 播放預覽影片。部分 MOV 編碼在個別 Windows 電腦上可能無法直接預覽；後續 V0.2 會改用 FFmpeg 抽幀與輸出，以提高相容性。
