# AuthenChart Kiosk — Windows

โปรแกรม Kiosk เปิด webapp แบบเต็มจอ ไม่มีแถบเบราว์เซอร์และปุ่มปิด
แสดงผลด้วย Microsoft Edge WebView2 ซึ่งมากับ Windows 10/11 อยู่แล้ว

## ดาวน์โหลด / ติดตั้ง

**[ดาวน์โหลด AuthenChartKiosk-Setup.exe (เวอร์ชันล่าสุด)](https://github.com/arofatsabuding/authenchart-kiosk-windows/releases/latest/download/AuthenChartKiosk-Setup.exe)**

1. เปิด `AuthenChartKiosk-Setup.exe` (ถ้า Windows SmartScreen เตือน กด **More info → Run anyway**)
2. เลือกโฟลเดอร์ติดตั้ง (ค่าเริ่มต้น `C:\Program Files\AuthenChart Kiosk`) และเลือกว่าจะสร้าง shortcut บน Desktop ไหม
3. เสร็จแล้วโปรแกรมจะเปิด `https://www.authenchart.com` แบบเต็มจอ และจะเปิดเองทุกครั้งที่เปิดเครื่อง (ปิดได้ในเมนูตั้งค่า)

ถอนการติดตั้ง: Settings → Apps → AuthenChart Kiosk (ค่าตั้งค่า/cookie ใน `%LOCALAPPDATA%\AuthenChartKiosk` ยังอยู่)

## เมนูผู้ดูแล

แตะ**ด้านบนกลางจอ** (พื้นที่ประมาณ 120×48 px ที่มองไม่เห็น) หรือกด **Ctrl + Shift + Q** เมนูจะขึ้นมา

- ⚙️ **ตั้งค่า**: แก้ URL ของ webapp, PIN ผู้ดูแล, เปิดแบบเต็มจอ, ปิดการซูม และเปิดอัตโนมัติเมื่อเปิดเครื่อง
- 🗗 **ยกเลิกเต็มจอ / ⛶ เต็มจอ**: สลับระหว่างเต็มจอกับหน้าต่างปกติ
- 🗕 **ย่อโปรแกรม**: ย่อลง taskbar (กดไอคอนที่ taskbar เพื่อกลับมา)
- 🏠 **กลับหน้าแรก**: เปิด URL ที่ตั้งไว้ใหม่
- ⬆️ **อัปเดต / 🔄 ตรวจสอบอัปเดต**: ดูเวอร์ชันล่าสุดจาก GitHub Releases แล้วติดตั้งทับให้เอง (Windows จะถามสิทธิ์ผู้ดูแล UAC)
- ⏻ **ปิดโปรแกรม**

โปรแกรมเช็คอัปเดตเองตอนเปิด ถ้ามีเวอร์ชันใหม่ ปุ่มในเมนูจะเปลี่ยนเป็น "⬆️ อัปเดตเป็น vX.Y.Z" (ไม่เด้งหน้าต่างให้ลูกค้าเห็น)

ถ้าตั้ง PIN ผู้ดูแลไว้ ต้องใส่ PIN ก่อนเมนูจะขึ้น ลูกค้าจะได้ปิดโปรแกรมหรือแก้ค่าเองไม่ได้

## ค่าตั้งค่า

เก็บที่ `%LOCALAPPDATA%\AuthenChartKiosk\config.json` แก้ผ่านเมนูตั้งค่าได้เลย ไม่ต้องเปิดไฟล์

| ค่า | ความหมาย | ค่าเริ่มต้น |
|---|---|---|
| `url` | ที่อยู่ webapp | `https://www.authenchart.com` |
| `fullscreen` | เปิดโปรแกรมแบบเต็มจอ | `true` |
| `exit_pin` | PIN ผู้ดูแลสำหรับเปิดเมนู ถ้าว่างไว้จะไม่ถาม | `""` |
| `zoom_disabled` | ปิดการซูม (Ctrl + ล้อเมาส์, Ctrl +/-, pinch) | `true` |
| `autostart` | เปิด Kiosk อัตโนมัติเมื่อเปิดเครื่อง (login Windows) | `true` |

- ถ้าวาง `config.json` ไว้ข้างไฟล์ .exe โปรแกรมจะใช้เป็นค่าตั้งต้นตอนเปิดครั้งแรก ดูตัวอย่างใน `config.example.json`
- cookie และ login ของหน้าเว็บเก็บไว้ที่ `%LOCALAPPDATA%\AuthenChartKiosk\webview` ปิดเปิดโปรแกรมใหม่แล้วไม่ต้อง login ใหม่
- หน้าเว็บเรียก AuthenAPI (`http://127.0.0.1:9333`) ได้ตามปกติ ทั้งพิมพ์และอ่านบัตร

## โครงสร้าง

- `kiosk.py`: เปิดหน้าต่าง, ค่าตั้งค่า และฟังก์ชันที่หน้าเว็บเรียกได้ (`window.pywebview.api.*`)
- `overlay.js`: เมนูด้านบนกลางจอ ใส่เข้าไปทุกหน้าหลังโหลดเสร็จ ใช้ Shadow DOM จึงไม่ตีกับ CSS ของหน้าเว็บ

## พัฒนา / build

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# รันจากโค้ด (ใส่ --debug เพื่อเปิด DevTools)
.venv\Scripts\python.exe kiosk.py
```

### Build ตัวติดตั้ง

ต้องมี [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install JRSoftware.InnoSetup`)

1. แก้ `APP_VERSION` ใน `kiosk.py` (เช่น `v1.0.1`)
2. build ตัวโปรแกรม แล้ว build ตัวติดตั้ง (PowerShell):
   ```powershell
   .venv\Scripts\python.exe -m PyInstaller kiosk.spec --noconfirm --distpath dist-release --workpath build
   & "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" /DAppVersion=1.0.1 installer\AuthenChartKiosk.iss
   ```
3. สร้าง GitHub release tag `v1.0.1` แนบไฟล์ `dist-release\AuthenChartKiosk-Setup.exe`

ชื่อไฟล์ต้องเป็น `AuthenChartKiosk-Setup.exe` เป๊ะ และ tag ต้องมีเลขสูงกว่า `APP_VERSION` ของเครื่องที่ติดตั้งอยู่ ระบบอัปเดตถึงจะเห็น
