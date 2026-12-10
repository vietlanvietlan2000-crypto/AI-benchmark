"""Giám sát GPU NVIDIA bằng nvidia-smi (không cần cài thêm thư viện).

Máy có thể có nhiều GPU (vd. card lắp sẵn + GPU Dock cắm ngoài). Thứ tự của nvidia-smi (theo khe PCI) thường khác
thứ tự LM Studio dùng (card mạnh trước), nên không đoán theo số thứ tự:
  - GPU chính (hiện trên thanh trạng thái, dùng để gợi ý model) = GPU nhiều VRAM nhất, trừ khi đặt AIBENCH_GPU_INDEX.
  - Khi chạy benchmark, đo mọi GPU rồi chỉ tính các GPU mà VRAM tăng lên trong lúc chạy (tức là GPU đang chạy model).
    Model đã nạp sẵn từ trước (VRAM không tăng) thì xem tiến trình llama-server.exe (LM Studio và Ollama đều chạy
    model trong tiến trình này) đang dùng GPU nào.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from typing import Any

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_FIELDS = "index,utilization.gpu,memory.used,temperature.gpu,power.draw"
_ACTIVE_MB = 400  # VRAM tăng quá mức này trong lúc chạy → GPU đó đang chạy model


def _num(s: str) -> float | None:
    try:
        return float(s.strip())
    except ValueError:  # "[N/A]"
        return None


def gpu_list() -> list[dict[str, Any]]:
    """Mọi GPU NVIDIA: index, tên, tổng / đã dùng VRAM (MB), driver, công suất. [] nếu không có nvidia-smi."""
    if not shutil.which("nvidia-smi"):
        return []
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name,memory.total,memory.used,driver_version,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10, creationflags=_NO_WINDOW,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    gpus = []
    for line in out.splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) != 6:
            continue
        try:
            idx = int(p[0])
        except ValueError:
            continue
        gpus.append({"index": idx, "name": p[1], "vram_total_mb": _num(p[2]), "vram_used_mb": _num(p[3]),
                     "driver": p[4], "power_w": _num(p[5])})
    return gpus


def main_index(gpus: list[dict[str, Any]] | None = None) -> int:
    """GPU chính: theo AIBENCH_GPU_INDEX nếu có, không thì GPU nhiều VRAM nhất."""
    env = os.environ.get("AIBENCH_GPU_INDEX", "").strip()
    if env.isdigit():
        return int(env)
    gpus = gpu_list() if gpus is None else gpus
    return max(gpus, key=lambda g: g["vram_total_mb"] or 0)["index"] if gpus else 0


def gpu_info(index: int | None = None, gpus: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Tên GPU, tổng VRAM (MB), phiên bản driver… của GPU `index` (mặc định GPU chính). {} nếu không có GPU.
    Kèm "others": các GPU còn lại (tên, VRAM) khi máy có nhiều GPU."""
    gpus = gpu_list() if gpus is None else gpus
    if not gpus:
        return {}
    idx = main_index(gpus) if index is None else index
    g = next((x for x in gpus if x["index"] == idx), gpus[0])
    info = {k: v for k, v in g.items()}
    others = [{"index": x["index"], "name": x["name"], "vram_total_mb": x["vram_total_mb"]} for x in gpus if x is not g]
    if others:
        info["others"] = others
    return info


def gpus_info(indexes: list[int]) -> dict[str, Any]:
    """Như gpu_info nhưng gộp nhiều GPU cùng chạy 1 model: tên nối bằng " + ", VRAM / công suất cộng lại."""
    gpus = gpu_list()
    sel = [g for g in gpus if g["index"] in indexes]
    if len(sel) <= 1:
        return gpu_info(sel[0]["index"] if sel else None, gpus)

    def add(k: str) -> float | None:
        v = [g[k] for g in sel if g[k] is not None]
        return sum(v) if v else None

    return {"name": " + ".join(g["name"] for g in sel), "vram_total_mb": add("vram_total_mb"),
            "vram_used_mb": add("vram_used_mb"), "driver": sel[0]["driver"], "power_w": add("power_w"),
            "indexes": [g["index"] for g in sel]}


def runner_gpus() -> list[int]:
    """GPU có tiến trình llama-server.exe (nơi LM Studio / Ollama chạy model) đang dùng. [] nếu không thấy."""
    if not shutil.which("nvidia-smi"):
        return []
    try:
        def q(*args: str) -> list[list[str]]:
            out = subprocess.run(["nvidia-smi", *args, "--format=csv,noheader"], capture_output=True, text=True,
                                 timeout=10, creationflags=_NO_WINDOW).stdout
            return [[x.strip() for x in ln.split(",")] for ln in out.splitlines() if ln.strip()]

        idx = {p[1]: int(p[0]) for p in q("--query-gpu=index,uuid") if len(p) == 2 and p[0].isdigit()}
        return sorted({idx[p[0]] for p in q("--query-compute-apps=gpu_uuid,process_name")
                       if len(p) == 2 and p[0] in idx and "llama-server" in p[1].lower()})
    except (OSError, subprocess.SubprocessError):
        return []


class GpuMonitor:
    """Lấy mẫu mọi GPU liên tục ở luồng nền; các số đo chỉ tính GPU đang chạy model (xem active()).

    Mỗi mẫu (sau khi gộp): {"t": giây kể từ lúc start, "util": %, "vram": MB, "temp": °C, "power": W}
    """

    def __init__(self, index: int | None = None, interval_ms: int = 500):
        self.index = index  # GPU dùng khi chưa thấy GPU nào tăng VRAM (None = GPU chính)
        self.interval_ms = interval_ms
        self.ticks: list[dict[str, Any]] = []  # {"t": ..., "g": {index: (util, vram, temp, power)}}
        self._proc: subprocess.Popen | None = None
        self._t0 = 0.0
        self._runner: list[int] | None = None  # GPU của tiến trình chạy model, hỏi 1 lần khi cần

    @property
    def available(self) -> bool:
        return bool(self.ticks) or self._proc is not None

    def start(self) -> None:
        if not shutil.which("nvidia-smi"):
            return
        if self.index is None:
            self.index = main_index()
        self._t0 = time.perf_counter()
        self._proc = subprocess.Popen(
            ["nvidia-smi", f"--query-gpu={_FIELDS}", "--format=csv,noheader,nounits", "-lms", str(self.interval_ms)],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=_NO_WINDOW,
        )
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        assert self._proc and self._proc.stdout
        cur: dict[int, tuple] = {}
        t = 0.0
        for line in self._proc.stdout:
            parts = line.split(",")
            if len(parts) != 5:
                continue
            try:
                idx = int(parts[0])
            except ValueError:
                continue
            if idx in cur:  # nvidia-smi in hết các GPU rồi mới sang lượt sau
                self.ticks.append({"t": t, "g": cur})
                cur = {}
            if not cur:
                t = round(time.perf_counter() - self._t0, 2)
            cur[idx] = tuple(_num(p) for p in parts[1:])
        if cur:
            self.ticks.append({"t": t, "g": cur})

    def stop(self) -> None:
        if self._proc:
            self._proc.terminate()
            self._proc = None

    def active(self) -> list[int]:
        """Các GPU đang chạy model: VRAM tăng quá _ACTIVE_MB trong lúc chạy. Không thấy thì là GPU chính."""
        lo: dict[int, float] = {}
        hi: dict[int, float] = {}
        for tk in self.ticks:
            for idx, (_, vram, _, _) in tk["g"].items():
                if vram is not None:
                    lo[idx] = min(lo.get(idx, vram), vram)
                    hi[idx] = max(hi.get(idx, vram), vram)
        act = sorted(i for i in hi if hi[i] - lo[i] > _ACTIVE_MB)
        if act:
            return act
        if self._runner is None and self.ticks:  # model nạp sẵn từ trước: VRAM không tăng
            self._runner = [i for i in runner_gpus() if i in hi]
        return self._runner or [self.index if self.index is not None else 0]

    @property
    def samples(self) -> list[dict[str, float | None]]:
        """Mẫu đã gộp các GPU đang chạy model: % dùng trung bình, VRAM và công suất cộng lại, nhiệt độ cao nhất."""
        act = self.active()
        out = []
        for tk in list(self.ticks):
            rows = [tk["g"][i] for i in act if i in tk["g"]]

            def col(n: int) -> list[float]:
                return [r[n] for r in rows if r[n] is not None]

            u, v, te, p = col(0), col(1), col(2), col(3)
            out.append({"t": tk["t"], "util": round(sum(u) / len(u), 1) if u else None, "vram": sum(v) if v else None,
                        "temp": max(te) if te else None, "power": round(sum(p), 2) if p else None})
        return out

    def mark(self) -> int:
        """Đánh dấu vị trí hiện tại, dùng với summary() để thống kê riêng 1 giai đoạn."""
        return len(self.ticks)

    def summary(self, since: int = 0) -> dict[str, float | None]:
        """Thống kê các mẫu từ vị trí `since`."""
        s = self.samples[since:]

        def col(k: str) -> list[float]:
            return [x[k] for x in s if x[k] is not None]

        def avg(v: list[float]) -> float | None:
            return round(sum(v) / len(v), 1) if v else None

        def mx(v: list[float]) -> float | None:
            return max(v) if v else None

        return {
            "util_avg": avg(col("util")),
            "util_max": mx(col("util")),
            "vram_peak_mb": mx(col("vram")),
            "temp_max": mx(col("temp")),
            "power_avg_w": avg(col("power")),
            "power_max_w": mx(col("power")),
            "energy_wh": self.energy_wh(since),
        }

    def energy_wh(self, since: int = 0) -> float | None:
        """Điện năng GPU đã tiêu thụ (Wh) từ vị trí `since`: cộng dồn công suất × thời gian giữa các mẫu."""
        s = [x for x in self.samples[max(0, since - 1):] if x["power"] is not None]
        if len(s) < 2:
            return None
        joules = sum((b["t"] - a["t"]) * (a["power"] + b["power"]) / 2 for a, b in zip(s, s[1:]))
        return round(joules / 3600, 3)

    def chart(self, max_points: int = 300) -> dict[str, Any]:
        """Dữ liệu biểu đồ theo định dạng chung của Module.run()."""
        s = self.samples
        step = max(1, len(s) // max_points)
        s = s[::step]
        return {
            "title": "GPU theo thời gian",
            "x": [x["t"] for x in s],
            "series": [
                {"name": "GPU sử dụng", "unit": "%", "data": [x["util"] for x in s]},
                {"name": "VRAM", "unit": "MB", "data": [x["vram"] for x in s]},
                {"name": "Nhiệt độ", "unit": "°C", "data": [x["temp"] for x in s]},
                {"name": "Công suất", "unit": "W", "data": [x["power"] for x in s]},
            ],
        }
