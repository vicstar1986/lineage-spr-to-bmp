# Lineage 1 SPR to BMP555 / SFD Converter (`spr_v20261223byHu_G`)

**by Hu & G (2026-12-23)**

專為天堂 1（Lineage 1）`.spr` 設計的通用解碼轉檔工具，完整相容舊版 `spr.exe` 輸出格式，同時解決舊版 `spr.exe` 無法解析**調色盤索引格式（`0xFF <色數>`）**的問題。

## 功能特色

- 支援 **調色盤索引 RGB555**（`0xFF 0x00` 256 色，以及 32、153、240 色等任意色數）
- 支援 **直接 16-bit RGB555**（無調色盤檔頭）
- 支援 **中文 / 非 ASCII 檔名**（`.sfd` 採 `cp950` 編碼輸出，Windows 繁中相容）
- 支援 **檔頭邊界異常防呆**：自動改用實際解碼像素邊界輸出（終端機提示 `bounds=CHECK`），避免裁切畫面
- 支援單檔、萬用字元 `*.spr`、整個資料夾批次轉檔
- 輸出格式 100% 相容 `sfd.exe` 回封：
  - `<stem>-a.bmp`：58 bytes、1×1 16-bit RGB555 佔位圖（透明色鍵 `0x7C00`）
  - `<stem>-000.bmp` 起：三位數補零的 16-bit RGB555 BMP（底色 `0x7C00`）
  - `<stem>.sfd`：CRLF 換行、Tab 分隔，每行帶 `CHARACTER` 標記

## 使用方式

```powershell
# 轉換單一檔案（輸出到目前資料夾）
python spr_v20261223byHu_G.py input.spr

# 指定輸出資料夾
python spr_v20261223byHu_G.py input.spr -o out_dir

# 批次轉換整個資料夾
python spr_v20261223byHu_G.py .\spr_folder -o out_dir