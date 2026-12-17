"""AI Bench Client: app Windows cho máy con.

Kết nối tới máy chủ AI Bench / AI Bench Spark qua Internet (Cloudflare Tunnel) hoặc LAN
bằng API chuẩn OpenAI (/v1/models, /v1/chat/completions). Giao diện là ui.html chạy trong
cửa sổ WebView2 (pywebview); mọi lời gọi mạng và đọc file nằm ở Python nên không vướng CORS.
Khóa API được mã hóa bằng Windows DPAPI (chỉ tài khoản Windows này giải được).
"""
from __future__ import annotations

import base64
import ctypes
import json
import os
import re
import sys
import threading
import time
import webbrowser
import zipfile
from ctypes import wintypes
from pathlib import Path
from xml.etree import ElementTree as ET

import httpx
import webview

APP = "AI Bench Client"
VERSION = "1.0.0"
DATA = Path(os.environ.get("APPDATA") or Path.home()) / APP
CFG = DATA / "config.json"
HIST = DATA / "history.json"
MAX_FILE_CHARS = 120_000
TEXT_EXT = {".txt", ".md", ".csv", ".tsv", ".json", ".log", ".xml", ".html", ".htm", ".yaml", ".yml",
            ".ini", ".cfg", ".toml", ".sql", ".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".cs",
            ".go", ".rs", ".php", ".rb", ".sh", ".bat", ".ps1", ".css", ".srt", ".vtt"}


def res(name: str) -> Path:
    """File đi kèm app (khi đóng gói PyInstaller nằm trong _MEIPASS)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base / name


# ---------- DPAPI: mã hóa khóa API theo tài khoản Windows ----------
class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(data: bytes, protect: bool) -> bytes:
    crypt, k32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(data, len(data))
    src = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out = _Blob()
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0x1, ctypes.byref(out)):  # 0x1 = UI_FORBIDDEN
        raise OSError("DPAPI lỗi")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        k32.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))


def enc_key(key: str) -> str:
    return base64.b64encode(_dpapi(key.encode(), True)).decode() if key else ""


def dec_key(blob: str) -> str:
    try:
        return _dpapi(base64.b64decode(blob), False).decode() if blob else ""
    except Exception:
        return ""


# ---------- Clipboard (WinAPI, chữ Unicode) ----------
def set_clipboard(text: str) -> bool:
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    k32.GlobalAlloc.restype = ctypes.c_void_p
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = [ctypes.c_void_p]
    k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    data = text.encode("utf-16-le") + b"\x00\x00"
    for _ in range(10):
        if u32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u32.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
        p = k32.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        k32.GlobalUnlock(h)
        return bool(u32.SetClipboardData(13, h))  # CF_UNICODETEXT
    finally:
        u32.CloseClipboard()


# ---------- Đọc chữ từ file đính kèm ----------
def _xml_text(xml: bytes, para_tag: str, text_tag: str) -> str:
    root = ET.fromstring(xml)
    out = []
    for p in root.iter(para_tag):
        s = "".join(t.text or "" for t in p.iter(text_tag))
        if s.strip():
            out.append(s)
    return "\n".join(out)


def extract_text(path: Path) -> tuple[str, str]:
    """Trả về (chữ, ghi chú). Ghi chú rỗng nếu đọc bình thường."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        r = PdfReader(str(path))
        pages = []
        for i, pg in enumerate(r.pages, 1):
            t = (pg.extract_text() or "").strip()
            if t:
                pages.append(f"[Trang {i}]\n{t}")
        if not pages:
            return "", "PDF không có lớp chữ (có thể là bản scan)"
        return "\n\n".join(pages), ""
    if ext == ".docx":
        with zipfile.ZipFile(path) as z:
            w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            return _xml_text(z.read("word/document.xml"), w + "p", w + "t"), ""
    if ext == ".pptx":
        a = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
        with zipfile.ZipFile(path) as z:
            names = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                           key=lambda n: int(re.findall(r"\d+", n)[-1]))
            parts = [f"[Slide {i}]\n{_xml_text(z.read(n), a + 'p', a + 't')}" for i, n in enumerate(names, 1)]
        return "\n\n".join(parts), ""
    if ext in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        wb = load_workbook(str(path), read_only=True, data_only=True)
        parts = []
        for ws in wb.worksheets:
            rows = []
            for row in ws.iter_rows(values_only=True):
                if any(v is not None for v in row):
                    rows.append("\t".join("" if v is None else str(v) for v in row))
            if rows:
                parts.append(f"[Sheet {ws.title}]\n" + "\n".join(rows))
        wb.close()
        return "\n\n".join(parts), ""
    if ext in TEXT_EXT or not ext:
        raw = path.read_bytes()
        for cs in ("utf-8-sig", "utf-16", "cp1258", "cp1252"):
            try:
                return raw.decode(cs), ""
            except UnicodeError:
                continue
        return raw.decode("utf-8", "replace"), ""
    raise ValueError("Chưa hỗ trợ loại file này")


# ---------- Cấu hình ----------
def load_cfg() -> dict:
    try:
        return json.loads(CFG.read_text("utf-8"))
    except Exception:
        return {}


def save_cfg(cfg: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = CFG.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), "utf-8")
    tmp.replace(CFG)


def norm_url(u: str) -> str:
    u = (u or "").strip().rstrip("/")
    if u and not re.match(r"^https?://", u, re.I):
        u = ("http://" if re.match(r"^(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)", u) else "https://") + u
    u = re.sub(r"/v1(/.*)?$", "", u)
    return u


ERRS = {
    401: "Khóa API sai hoặc đã bị thu hồi. Xin khóa mới từ máy chủ.",
    403: "Khóa này không được phép dùng model đó.",
    404: "Không thấy model hoặc địa chỉ. Kiểm tra lại tên model / địa chỉ máy chủ.",
    429: "Nhập sai khóa nhiều lần, bị tạm chặn. Chờ khoảng 10 phút.",
    502: "Máy chủ không phản hồi: máy chủ hoặc đường hầm đang tắt.",
    503: "Máy chủ đang bận (đang chạy benchmark hoặc chưa sẵn sàng). Thử lại sau ít phút.",
    530: "Đường hầm Cloudflare không tồn tại: link đã đổi hoặc máy chủ đã tắt đường hầm.",
}


def err_text(status: int, body: str) -> str:
    msg = ""
    try:
        msg = json.loads(body).get("error", {}).get("message", "")
    except Exception:
        pass
    base = ERRS.get(status, f"Máy chủ báo lỗi {status}.")
    return f"{base}\n({msg})" if msg and status not in (502, 530) else base


def net_err(e: Exception) -> str:
    if isinstance(e, httpx.ConnectError):
        return "Không kết nối được máy chủ. Kiểm tra địa chỉ, mạng Internet, và máy chủ có đang bật không."
    if isinstance(e, httpx.TimeoutException):
        return "Máy chủ phản hồi quá lâu (hết thời gian chờ)."
    return f"Lỗi mạng: {e}"


# ---------- API cho giao diện ----------
class Api:
    def __init__(self) -> None:
        self.window: webview.Window | None = None
        self._stops: dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    # cấu hình
    def _conn(self) -> tuple[str, str]:
        c = load_cfg()
        return c.get("url", ""), dec_key(c.get("key", ""))

    def get_config(self) -> dict:
        c = load_cfg()
        key = dec_key(c.get("key", ""))
        return {"url": c.get("url", ""), "has_key": bool(key), "key_hint": key[-4:] if key else "",
                "model": c.get("model", ""), "show_reasoning": c.get("show_reasoning", False),
                "version": VERSION}

    def set_pref(self, name: str, value) -> bool:
        if name not in ("model", "show_reasoning"):
            return False
        with self._lock:
            c = load_cfg()
            c[name] = value
            save_cfg(c)
        return True

    def _models(self, url: str, key: str) -> dict:
        if not url:
            return {"ok": False, "error": "Chưa nhập địa chỉ máy chủ."}
        if not key:
            return {"ok": False, "error": "Chưa nhập khóa API."}
        try:
            r = httpx.get(url + "/v1/models", headers={"Authorization": f"Bearer {key}"}, timeout=20)
        except Exception as e:
            return {"ok": False, "error": net_err(e)}
        if r.status_code != 200:
            return {"ok": False, "error": err_text(r.status_code, r.text)}
        try:
            data = r.json().get("data", [])
        except Exception:
            return {"ok": False, "error": "Địa chỉ này không phải máy chủ AI Bench (trả về không đúng định dạng)."}
        server = ""
        try:
            h = httpx.get(url + "/health", timeout=10).json()
            server = h.get("server") or h.get("name") or ""
        except Exception:
            pass
        models = [{"id": m.get("id"), "owned_by": m.get("owned_by", "")} for m in data if m.get("id")]
        return {"ok": True, "models": models, "server": server}

    def save_config(self, url: str, key: str) -> dict:
        url = norm_url(url)
        old_url, old_key = self._conn()
        key = (key or "").strip() or old_key
        res_ = self._models(url, key)
        if res_["ok"]:
            with self._lock:
                c = load_cfg()
                c.update(url=url, key=enc_key(key))
                save_cfg(c)
        res_["url"] = url
        return res_

    def models(self) -> dict:
        return self._models(*self._conn())

    def forget(self) -> bool:
        with self._lock:
            c = load_cfg()
            c.pop("key", None)
            save_cfg(c)
        return True

    # trò chuyện (stream)
    def _emit(self, rid: str, kind: str, data) -> None:
        if self.window:
            try:
                self.window.evaluate_js(f"window.onStream({json.dumps(rid)},{json.dumps(kind)},{json.dumps(data, ensure_ascii=False)})")
            except Exception:
                pass

    def chat(self, rid: str, model: str, messages: list, opts: dict | None = None) -> bool:
        stop = threading.Event()
        self._stops[rid] = stop
        threading.Thread(target=self._chat, args=(rid, model, messages, opts or {}, stop), daemon=True).start()
        return True

    def stop(self, rid: str) -> bool:
        ev = self._stops.get(rid)
        if ev:
            ev.set()
        return bool(ev)

    def _chat(self, rid, model, messages, opts, stop) -> None:
        url, key = self._conn()
        body = {"model": model, "messages": messages, "stream": True, "stream_options": {"include_usage": True}}
        for k in ("temperature", "max_tokens"):
            if opts.get(k) is not None:
                body[k] = opts[k]
        t0 = time.time()
        first = None
        usage = None
        buf, rbuf, last = [], [], 0.0

        def flush(force=False):
            nonlocal last
            now = time.time()
            if (buf or rbuf) and (force or now - last > 0.06):
                if rbuf:
                    self._emit(rid, "reasoning", "".join(rbuf)); rbuf.clear()
                if buf:
                    self._emit(rid, "delta", "".join(buf)); buf.clear()
                last = now

        try:
            if not url or not key:
                raise RuntimeError("Chưa cài đặt kết nối. Vào Cài đặt để nhập địa chỉ và khóa.")
            timeout = httpx.Timeout(connect=20, read=600, write=60, pool=20)
            with httpx.Client(timeout=timeout) as cli:
                with cli.stream("POST", url + "/v1/chat/completions", json=body,
                                headers={"Authorization": f"Bearer {key}"}) as r:
                    if r.status_code != 200:
                        r.read()
                        raise RuntimeError(err_text(r.status_code, r.text))
                    for line in r.iter_lines():
                        if stop.is_set():
                            break
                        if not line.startswith("data:"):
                            continue
                        payload = line[5:].strip()
                        if payload == "[DONE]":
                            break
                        try:
                            ev = json.loads(payload)
                        except Exception:
                            continue
                        if ev.get("error"):
                            raise RuntimeError(str(ev["error"].get("message", ev["error"])))
                        if ev.get("usage"):
                            usage = ev["usage"]
                        for ch in ev.get("choices") or []:
                            d = ch.get("delta") or {}
                            rc = d.get("reasoning_content") or d.get("reasoning")
                            if rc:
                                rbuf.append(rc)
                                first = first or time.time()
                            if d.get("content"):
                                buf.append(d["content"])
                                first = first or time.time()
                        flush()
            flush(True)
            dt = time.time() - (first or t0)
            tps = (usage or {}).get("completion_tokens", 0) / dt if usage and dt > 0 else None
            self._emit(rid, "done", {"stopped": stop.is_set(), "seconds": round(time.time() - t0, 1),
                                     "first": round((first or time.time()) - t0, 1),
                                     "tps": round(tps, 1) if tps else None, "usage": usage})
        except Exception as e:
            flush(True)
            msg = str(e) if isinstance(e, RuntimeError) else net_err(e)
            self._emit(rid, "error", msg)
        finally:
            self._stops.pop(rid, None)

    # file
    def pick_files(self, multiple: bool = True) -> list:
        types = ("Tài liệu (*.txt;*.md;*.pdf;*.docx;*.xlsx;*.pptx;*.csv;*.json)", "Tất cả (*.*)")
        paths = self.window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=multiple, file_types=types) or []
        out = []
        for p in paths:
            p = Path(p)
            item = {"name": p.name}
            try:
                text, note = extract_text(p)
                text = text.strip()
                if len(text) > MAX_FILE_CHARS:
                    note = f"Quá dài, chỉ lấy {MAX_FILE_CHARS:,} ký tự đầu".replace(",", ".")
                    text = text[:MAX_FILE_CHARS]
                item.update(text=text, chars=len(text), note=note)
                if not text:
                    item["error"] = note or "File không có chữ"
            except Exception as e:
                item["error"] = str(e) or type(e).__name__
            out.append(item)
        return out

    def save_text(self, name: str, text: str) -> dict:
        p = self.window.create_file_dialog(webview.SAVE_DIALOG, save_filename=name,
                                           file_types=("Văn bản (*.txt;*.md)", "Tất cả (*.*)"))
        if not p:
            return {"ok": False}
        p = p[0] if isinstance(p, (list, tuple)) else p
        Path(p).write_text(text, "utf-8")
        return {"ok": True, "path": str(p)}

    def copy(self, text: str) -> bool:
        return set_clipboard(text)

    def open_url(self, url: str) -> bool:
        if re.match(r"^https?://", url or "", re.I):
            webbrowser.open(url)
            return True
        return False

    # lịch sử hội thoại
    def history_load(self) -> list:
        try:
            return json.loads(HIST.read_text("utf-8"))
        except Exception:
            return []

    def history_save(self, convs: list) -> bool:
        DATA.mkdir(parents=True, exist_ok=True)
        tmp = HIST.with_suffix(".tmp")
        tmp.write_text(json.dumps(convs[:200], ensure_ascii=False), "utf-8")
        tmp.replace(HIST)
        return True


def main() -> None:
    api = Api()
    html = res("ui.html").read_text("utf-8")
    win = webview.create_window(f"{APP} {VERSION}", html=html, js_api=api, width=1200, height=820,
                                min_size=(860, 580), background_color="#0f1115", text_select=True)
    api.window = win
    webview.start(debug=os.environ.get("AIBC_DEBUG") == "1", private_mode=False,
                  storage_path=str(DATA / "webview"))


if __name__ == "__main__":
    main()
