import tkinter as tk

from utils.config_manager import load_config


class ProgressWindow:
    def __init__(self):
        self.root = None
        self.window = None
        self.progress_label = None
        self.cancelled = False

        config = load_config()

        self.font_size = config.getint('Appearance', 'font_size', fallback=11)
        self.window_width = config.getint('Appearance', 'window_width', fallback=500)
        self.window_height = config.getint('Appearance', 'window_height', fallback=150)

    def create(self):
        self.root = tk.Tk()
        self.root.withdraw()

        self.window = tk.Toplevel(self.root)
        self.window.title("進行状況")
        self.window.protocol("WM_DELETE_WINDOW", self._cancel)
        self.window.geometry(f"{self.window_width}x{self.window_height}")
        self.window.resizable(False, False)

        # ウィンドウを中央に配置
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")

        self.progress_label = tk.Label(
            self.window,
            text="計算処理を開始します...",
            font=("MS Gothic", self.font_size),
            wraplength=self.window_width - 50,
            justify=tk.LEFT,
            padx=20,
            pady=20
        )
        self.progress_label.pack(expand=True, fill=tk.BOTH)

        self.window.update()

    def _cancel(self) -> None:
        # 破棄したウィジェットを update で触ると TclError になるため、参照も外す
        self.cancelled = True
        self.window.destroy()
        self.window = None
        self.progress_label = None

    def update(self, message: str):
        if self.progress_label:
            self.progress_label.config(text=message)
            self.window.update()

    def close(self):
        if self.window:
            self.window.destroy()
        if self.root:
            self.root.destroy()
