# kiosk.py
# ==============================================================
# Kiosk สำหรับ Windows — เปิด webapp แบบเต็มจอ (ไม่มีแถบเบราว์เซอร์/ปุ่มปิด)
# ใช้ pywebview + Microsoft Edge WebView2 (มากับ Windows 10/11 อยู่แล้ว)
#
# - แตะด้านบนกลางจอ (หรือกด Ctrl+Shift+Q) -> เมนู: ตั้งค่า / ยกเลิกเต็มจอ / ย่อโปรแกรม / กลับหน้าแรก / ปิดโปรแกรม
# - ตั้งค่า (URL, PIN ผู้ดูแล, เต็มจอ, ปิดซูม) เก็บที่ %LOCALAPPDATA%\AuthenChartKiosk\config.json
# - ตัวเมนูอยู่ใน overlay.js (ฉีดเข้าทุกหน้า)
# ==============================================================

import json
import os
import shutil
import sys
import tempfile
import threading
import urllib.request

import webview

APP_NAME = "AuthenChart Kiosk"
APP_VERSION = "v1.0.2"

# ✅ อัปเดตผ่าน GitHub Releases — release ต้องแนบไฟล์ชื่อ UPDATE_ASSET_NAME เป๊ะ
GITHUB_REPO = "arofatsabuding/authenchart-kiosk-windows"
UPDATE_ASSET_NAME = "AuthenChartKiosk-Setup.exe"

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
    RES_DIR = getattr(sys, "_MEIPASS", APP_DIR)  # ไฟล์ที่แพ็กมากับ .exe (overlay.js)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
    RES_DIR = APP_DIR

# ✅ เก็บ config / cookie ใน %LOCALAPPDATA% — เขียนได้เสมอแม้ติดตั้งไว้ใน Program Files
DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or APP_DIR, "AuthenChartKiosk")
os.makedirs(DATA_DIR, exist_ok=True)
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
LEGACY_CONFIG_FILE = os.path.join(APP_DIR, "config.json")  # ถ้ามี config.json ข้าง .exe ใช้เป็นค่าตั้งต้น

# ✅ .exe แบบไม่มีหน้าต่างคอนโซลไม่มี stdout/stderr — เขียน log ลงไฟล์แทน
#    และกันอีโมจิ/ภาษาไทยทำให้ print พังบน console ภาษาไทย (cp874)
if sys.stdout is None or sys.stderr is None:
    _log = open(os.path.join(DATA_DIR, "kiosk.log"), "w", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _log
    sys.stderr = sys.stderr or _log
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(errors="replace")
    except Exception:
        pass

DEFAULT_CONFIG = {
    "url": "https://www.authenchart.com",
    "fullscreen": True,       # เปิดโปรแกรมแบบเต็มจอ
    "exit_pin": "",           # PIN ผู้ดูแลสำหรับเปิดเมนู (ว่าง = ไม่ถาม)
    "zoom_disabled": True,    # ปิดการซูมด้วย Ctrl+ล้อเมาส์ / pinch
    "autostart": True,        # เปิด kiosk อัตโนมัติเมื่อเปิดเครื่อง (login Windows)
}

_cfg_lock = threading.Lock()


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if not os.path.exists(CONFIG_FILE) and os.path.isfile(LEGACY_CONFIG_FILE):
        try:
            shutil.copy2(LEGACY_CONFIG_FILE, CONFIG_FILE)
        except OSError:
            pass
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg.update({k: v for k, v in json.load(f).items() if k in DEFAULT_CONFIG})
    except FileNotFoundError:
        save_config(cfg)
    except Exception as e:
        print("⚠️ อ่าน config.json ไม่สำเร็จ ใช้ค่าเริ่มต้น:", e)
    return cfg


def save_config(cfg):
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG_FILE)


def home_url(cfg):
    return str(cfg.get("url") or "").strip() or DEFAULT_CONFIG["url"]


# ---------------------------------------------------------------- เปิดอัตโนมัติ / กันเปิดซ้อน

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE = "AuthenChartKiosk"


def set_autostart(enabled):
    """
    ✅ เปิดอัตโนมัติเมื่อ login Windows ผ่าน registry HKCU Run ของผู้ใช้คนนี้ (ไม่ต้องใช้สิทธิ์ admin)
    เรียกทุกครั้งที่เปิดโปรแกรม — ถ้าย้ายโฟลเดอร์ติดตั้ง path จะอัปเดตตามเอง
    """
    if not getattr(sys, "frozen", False):
        return  # รันจาก .py ไม่ลงทะเบียน
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0,
                            winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, _RUN_VALUE, 0, winreg.REG_SZ, f'"{sys.executable}"')
            else:
                try:
                    winreg.DeleteValue(key, _RUN_VALUE)
                except FileNotFoundError:
                    pass
    except OSError as e:
        print("⚠️ ตั้งค่าเปิดอัตโนมัติไม่สำเร็จ:", e)


_instance_mutex = None


def ensure_single_instance():
    """
    ✅ เปิดได้ทีละหน้าต่าง — ถ้ามีตัวที่เปิดอยู่แล้ว (เช่น เปิดอัตโนมัติไปแล้ว แล้วกด shortcut ซ้ำ)
    ดึงหน้าต่างเดิมขึ้นมาแทน แล้วคืน False
    """
    global _instance_mutex
    import ctypes
    k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
    _instance_mutex = k32.CreateMutexW(None, False, "Local\\AuthenChartKioskSingleInstance")
    if k32.GetLastError() != 183:  # ERROR_ALREADY_EXISTS
        return True
    hwnd = u32.FindWindowW(None, APP_NAME)
    if hwnd:
        u32.ShowWindow(hwnd, 9)  # SW_RESTORE
        u32.SetForegroundWindow(hwnd)
    return False


# ---------------------------------------------------------------- อัปเดต

def _parse_version(v):
    """แปลง 'v1.2.3' หรือ '1.2.3' เป็น tuple (1,2,3) เพื่อเทียบเวอร์ชันแบบตัวเลข"""
    v = (v or "").strip().lstrip("vV")
    parts = []
    for p in v.split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def _http_get(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "AuthenChartKiosk",
                                               "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def check_for_update():
    """คืน dict: has_update, latest, download_url, error"""
    url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
    try:
        with _http_get(url, 10) as res:
            data = json.loads(res.read().decode("utf-8"))
    except Exception as e:
        return {"has_update": False, "latest": None, "download_url": None, "error": f"เช็คอัปเดตไม่สำเร็จ: {e}"}
    latest = data.get("tag_name") or ""
    download_url = next((a.get("browser_download_url") for a in data.get("assets", [])
                         if a.get("name") == UPDATE_ASSET_NAME), None)
    if not latest:
        return {"has_update": False, "latest": None, "download_url": None, "error": "ไม่พบข้อมูลเวอร์ชันจาก GitHub"}
    if not download_url:
        return {"has_update": False, "latest": latest, "download_url": None,
                "error": f"ไม่พบไฟล์ {UPDATE_ASSET_NAME} ใน release ล่าสุด"}
    return {"has_update": _parse_version(latest) > _parse_version(APP_VERSION),
            "latest": latest, "download_url": download_url, "error": None}


def download_and_run_installer(download_url):
    """
    ดาวน์โหลดตัวติดตั้งเวอร์ชันใหม่ไว้ในโฟลเดอร์ชั่วคราว แล้วรันแบบ /SILENT
    ตัวติดตั้งจะขอสิทธิ์ admin (UAC) ปิดโปรแกรมนี้ ติดตั้งทับโฟลเดอร์เดิม แล้วเปิดโปรแกรมใหม่เอง
    """
    if not getattr(sys, "frozen", False):
        raise RuntimeError("อัปเดตได้เฉพาะตอนรันเป็น .exe ที่ติดตั้งด้วยตัวติดตั้ง")
    setup_path = os.path.join(tempfile.gettempdir(), UPDATE_ASSET_NAME)
    tmp = setup_path + ".part"
    with _http_get(download_url, 60) as res, open(tmp, "wb") as f:
        shutil.copyfileobj(res, f, 64 * 1024)
    os.replace(tmp, setup_path)
    # ✅ ต้องใช้ ShellExecute (os.startfile) ไม่ใช่ subprocess — ตัวติดตั้งต้องการสิทธิ์ admin
    # subprocess.Popen จะล้มด้วย error 740 ส่วน ShellExecute จะเด้งหน้าต่าง UAC ให้กดยืนยัน
    # (ถ้ากดยกเลิก UAC จะ raise OSError และโปรแกรมทำงานต่อตามปกติ)
    os.startfile(setup_path, "open", "/SILENT /SP- /SUPPRESSMSGBOXES /NORESTART")


class KioskApi:
    """ฟังก์ชันที่ overlay.js เรียกผ่าน window.pywebview.api.* (ทุกตัวคืนค่าเป็น Promise ฝั่ง JS)"""

    def __init__(self, cfg):
        self._cfg = cfg
        self._window = None       # ต้องขึ้นต้นด้วย _ ไม่งั้น pywebview จะพยายามเปิดให้ JS เข้าถึงทั้ง object
        self._fullscreen = bool(cfg.get("fullscreen", True))
        self._update = None       # ผลเช็คอัปเดตล่าสุด (เช็คเองตอนเปิดโปรแกรม)
        self._update_lock = threading.Lock()

    # ---- สถานะ / PIN
    def get_state(self):
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "fullscreen": self._fullscreen,
            "pin_set": bool(self._cfg.get("exit_pin")),
            "update": self._update,
        }

    def check_pin(self, pin=""):
        expected = str(self._cfg.get("exit_pin") or "")
        return not expected or str(pin) == expected

    # ---- ตั้งค่า
    def get_config(self):
        with _cfg_lock:
            return dict(self._cfg)

    def save_config(self, data):
        try:
            url = str(data.get("url") or "").strip()
            if not url.lower().startswith(("http://", "https://")):
                return {"ok": False, "error": "URL ต้องขึ้นต้นด้วย http:// หรือ https://"}
            with _cfg_lock:
                self._cfg.update({
                    "url": url,
                    "exit_pin": str(data.get("exit_pin") or "").strip(),
                    "fullscreen": bool(data.get("fullscreen", True)),
                    "zoom_disabled": bool(data.get("zoom_disabled", True)),
                    "autostart": bool(data.get("autostart", True)),
                })
                save_config(self._cfg)
            set_autostart(self._cfg["autostart"])
            print(f"💾 บันทึกการตั้งค่า -> {url}")
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": f"บันทึกไม่สำเร็จ: {e}"}

    # ---- หน้าต่าง
    def toggle_fullscreen(self):
        if self._window is not None:
            self._window.toggle_fullscreen()
            self._fullscreen = not self._fullscreen
        return self._fullscreen

    def minimize(self):
        if self._window is not None:
            self._window.minimize()
        return True

    def get_home_url(self):
        # ✅ ให้หน้าเว็บเปลี่ยนหน้าเอง (location.href) — ถ้าใช้ window.load_url() กับ webapp นี้
        #    pywebview จะค้างรอ event "loaded" ที่ไม่มาอีก และเรียก JS ไม่ได้อีกเลย
        return home_url(self._cfg)

    # ---- อัปเดต
    def check_update(self):
        with self._update_lock:
            self._update = check_for_update()
            print("🔎 เช็คอัปเดต:", self._update)
            return self._update

    def apply_update(self):
        info = self._update or self.check_update()
        if not info.get("has_update") or not info.get("download_url"):
            return {"ok": False, "error": info.get("error") or "ใช้เวอร์ชันล่าสุดอยู่แล้ว"}
        try:
            download_and_run_installer(info["download_url"])
        except Exception as e:
            return {"ok": False, "error": f"อัปเดตไม่สำเร็จ: {e}"}
        # ตัวติดตั้งเริ่มทำงานแล้ว — ปิดโปรแกรมนี้ให้ติดตั้งทับได้ (ตัวติดตั้งจะเปิดโปรแกรมใหม่ให้เอง)
        threading.Timer(0.3, lambda: os._exit(0)).start()
        return {"ok": True}

    def exit_app(self):
        if self._window is not None:
            self._window.destroy()
        return True


def _overlay_script(cfg):
    with open(os.path.join(RES_DIR, "overlay.js"), "r", encoding="utf-8") as f:
        js = f.read()
    opts = {"zoom_disabled": bool(cfg.get("zoom_disabled", True))}
    return js.replace("__KIOSK_OPTS__", json.dumps(opts))


def _allow_real_popups():
    """
    ✅ ให้ window.open() / target=_blank เปิดเป็นหน้าต่าง popup จริงของ WebView2
    ปกติ pywebview ดัก NewWindowRequested แล้วส่ง URL ไปเปิดในเบราว์เซอร์ภายนอก
    -> window.open() ในหน้าเว็บได้ null กลับไป (เว็บมองว่าโดนบล็อก popup) และหลุดออกจาก kiosk
    ถ้าไม่ handle event นี้ WebView2 จะเปิด popup เป็นหน้าต่างของตัวเอง (cookie/login ชุดเดียวกัน)
    และ window.opener / postMessage / window.close() ใช้ได้ตามปกติ
    """
    try:
        from webview.platforms import edgechromium

        def on_new_window_request(self, sender, args):
            pass  # ไม่ตั้ง Handled -> WebView2 เปิด popup เอง

        edgechromium.EdgeChrome.on_new_window_request = on_new_window_request
    except Exception as e:
        print("⚠️ เปิดใช้ popup ไม่สำเร็จ:", e)


def main():
    if getattr(sys, "frozen", False) and not ensure_single_instance():
        print("ℹ️ Kiosk เปิดอยู่แล้ว — ดึงหน้าต่างเดิมขึ้นมาแทน")
        return
    cfg = load_config()
    set_autostart(bool(cfg.get("autostart", True)))
    _allow_real_popups()
    url = home_url(cfg)
    print(f"🖥️ {APP_NAME} {APP_VERSION} -> {url}")

    api = KioskApi(cfg)
    window = webview.create_window(
        APP_NAME,
        url=url,
        js_api=api,
        fullscreen=bool(cfg.get("fullscreen", True)),
        width=1280,
        height=800,
        min_size=(800, 600),
        background_color="#FFFFFF",
        text_select=True,
        zoomable=not cfg.get("zoom_disabled", True),
    )
    api._window = window

    # เช็คอัปเดตเงียบ ๆ ตอนเปิดโปรแกรม — ถ้ามีเวอร์ชันใหม่ จะขึ้นปุ่มอัปเดตในเมนูผู้ดูแล
    # (ไม่เด้งหน้าต่างให้ลูกค้าเห็น)
    if getattr(sys, "frozen", False):
        threading.Timer(5, api.check_update).start()

    def on_loaded():
        try:
            window.evaluate_js(_overlay_script(api._cfg))
        except Exception as e:
            print("⚠️ ใส่เมนู kiosk ไม่สำเร็จ:", e)

    window.events.loaded += on_loaded

    # private_mode=False -> เก็บ cookie / localStorage ไว้ (ไม่ต้อง login ใหม่ทุกครั้ง)
    webview.settings["OPEN_DEVTOOLS_IN_DEBUG"] = False
    webview.start(
        gui="edgechromium",
        private_mode=False,
        storage_path=os.path.join(DATA_DIR, "webview"),
        debug="--debug" in sys.argv,
    )


if __name__ == "__main__":
    main()
