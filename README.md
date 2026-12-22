# Lineage 1 SPR to BMP555 / SFD Converter (`spr_v20261223byHu_G`)

**by Hu & G (2026-12-23)**

專為天堂 1（Lineage 1）`.spr` 設計的通用解碼轉檔工具，完整相容舊版 `spr.exe`（`7573 / 風荒龍`）輸出格式，同時解決舊版 `spr.exe` 無法解析**調色盤索引格式（`0xFF <色數>`）**的問題。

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
python spr_v20261223byHu_G.py 4218-0.spr

# 指定輸出資料夾
python spr_v20261223byHu_G.py 4218-0.spr -o out_dir

# 批次轉換整個資料夾
python spr_v20261223byHu_G.py .\spr_folder -o out_dir
```

## 打包成 Windows `spr.exe`

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --name spr spr_v20261223byHu_G.py
```

打包完成後在 `dist\spr.exe`，即可照舊習慣直接執行：

```bat
spr 4218-0.spr
```

## 實測相容性

已在 13 種不同類型的 `.spr` 素材抽樣實測全部通過（含 `PAL32`、`PAL153`、`PAL240`、`PAL256` 與直接 `RGB555`）：

- 角色／怪物動作：`4218-0`～`4218-55`、四色（`183` / `185`）、紅色妖魔（`6010`）、白金歐吉（`1020`）、漫波吐（`4168`）、巨大守護馬以（`6290`）、浮士德惡靈死亡（`5969` / `5979`）
- 大型 Boss：風荒龍（`7573`）、火荒龍（`7559`）、地荒龍（`7566`）、水荒龍（`7580`）
- 魔法／特效：起死回生魔法特效（`754`）、藍球（`7805`）、黃球（`7684`）

> 若某個 `.spr` 檔報錯 `unpack_from requires a buffer of at least ...`，請先確認該檔案是否從正確版本的 `.pak / .idx` 解包（檔頭開頭應為 `0xFF` 調色盤標記或有效影格數，而非半截 RLE 像素資料）。

## 等角座標公式

```python
x = 24 * ((tx + 1) // 2 + ty)
y = -12 * (tx // 2 - ty)
```
