import json
import queue
import sys
import threading
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, scrolledtext

from fetcher import get_price, FetchError
from notifier import notify_feishu

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent

CONFIG_PATH = APP_DIR / "config.json"
STATE_PATH = APP_DIR / "state.json"


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class MonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DT生活 · 价格监控")
        self.root.geometry("640x460")
        self.root.minsize(520, 380)
        self.config = load_json(CONFIG_PATH, {})
        self.queue = queue.Queue()
        self.stop_event = threading.Event()
        self._build_ui()
        self._start_worker()
        self.root.after(300, self._poll_queue)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill=tk.X)
        self.name_var = tk.StringVar(value="等待首次采集...")
        ttk.Label(top, textvariable=self.name_var, font=("Microsoft YaHei", 11)).pack(anchor=tk.W)
        self.price_var = tk.StringVar(value="--")
        ttk.Label(
            top, textvariable=self.price_var,
            font=("Microsoft YaHei", 34, "bold"), foreground="#ff5722",
        ).pack(anchor=tk.W, pady=(6, 0))
        self.status_var = tk.StringVar(value="状态：启动中")
        ttk.Label(
            top, textvariable=self.status_var,
            font=("Microsoft YaHei", 9), foreground="#666666",
        ).pack(anchor=tk.W, pady=(4, 0))

        btn_bar = ttk.Frame(self.root, padding=(12, 0, 12, 8))
        btn_bar.pack(fill=tk.X)
        ttk.Button(btn_bar, text="立即检查", command=self._manual_check).pack(side=tk.LEFT)
        interval = self.config.get("interval_seconds", 300)
        ttk.Label(
            btn_bar, text="检查间隔：{} 秒".format(interval), foreground="#666666",
        ).pack(side=tk.LEFT, padx=12)

        log_frame = ttk.Frame(self.root, padding=(12, 0, 12, 12))
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log_box = scrolledtext.ScrolledText(
            log_frame, height=12, font=("Consolas", 9), state=tk.DISABLED,
        )
        self.log_box.pack(fill=tk.BOTH, expand=True)

    def _log(self, text):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.insert(tk.END, "[{}] {}\n".format(ts, text))
        self.log_box.see(tk.END)
        self.log_box.configure(state=tk.DISABLED)

    def _start_worker(self):
        worker = threading.Thread(target=self._worker_loop, daemon=True)
        worker.start()

    def _worker_loop(self):
        while not self.stop_event.is_set():
            self._do_check()
            self.stop_event.wait(self.config.get("interval_seconds", 300))

    def _manual_check(self):
        threading.Thread(target=self._do_check, daemon=True).start()

    def _do_check(self):
        try:
            result = get_price(self.config)
        except FetchError as e:
            self.queue.put(("error", str(e)))
            return
        except Exception as e:
            self.queue.put(("error", "未预期错误: {}: {}".format(type(e).__name__, e)))
            return
        self.queue.put(("result", result))

    def _poll_queue(self):
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break
            if kind == "result":
                self._handle_result(payload)
            else:
                self._handle_error(payload)
        self.root.after(300, self._poll_queue)

    def _handle_result(self, result):
        price = result["price"]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.price_var.set("¥{:.2f}".format(price))
        if result.get("goods_name"):
            self.name_var.set(result["goods_name"])
        state = load_json(STATE_PATH, {})
        last = state.get("last_price")
        if last is None:
            self._log("首次记录基准价：¥{:.2f}".format(price))
        elif round(float(last), 2) == round(float(price), 2):
            self._log("价格未变：¥{:.2f}".format(price))
        else:
            change = price - float(last)
            direction = "上涨" if change > 0 else "下跌"
            msg = "价格{}：¥{:.2f} → ¥{:.2f}（{:+.2f}）".format(
                direction, float(last), price, change
            )
            self._log(msg)
            ok, resp = notify_feishu(
                self.config.get("feishu_webhook", ""),
                "DT生活 价格提醒\n{}\n{}".format(result.get("goods_name", ""), msg),
            )
            if ok:
                self._log("飞书通知已发送：{}".format(resp[:120]))
            else:
                self._log("飞书通知未发送：{}".format(resp))
        save_json(STATE_PATH, {
            "last_price": price,
            "last_check": now,
            "goods_name": result.get("goods_name", ""),
        })
        self.status_var.set("状态：正常 · 上次检查 {}".format(now))
        self._log(
            "采集成功 ¥{:.2f}（原价={} 已砍={} 门市价={}）".format(
                price, result.get("origin_price"),
                result.get("already_grade_amount"), result.get("refer_price"),
            )
        )

    def _handle_error(self, message):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.status_var.set("状态：异常 · {}".format(now))
        self._log("错误：{}".format(message))

    def _on_close(self):
        self.stop_event.set()
        self.root.destroy()


def main():
    root = tk.Tk()
    MonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()