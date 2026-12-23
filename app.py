"""Chinese Windows desktop interface for AVIF, PNG and JXL conversion."""
import os
import queue
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from converter import convert_image


class ConverterApp:
    def __init__(self, root):
        self.root = root
        self.files = []
        self.running = False
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.output = tk.StringVar()
        self.mode = tk.StringVar(value="crop")
        self.quality = tk.IntVar(value=95)
        self.status = tk.StringVar(value="请添加 AVIF、PNG 或 JXL 图片，或选择包含图片的文件夹。")
        root.title("AVIF / PNG / JXL 转 JPG · 1200 × 1500")
        root.geometry("900x720")
        root.minsize(780, 640)
        root.configure(bg="#f3f5f9")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background="#f3f5f9")
        style.configure("TLabel", background="#f3f5f9", font=("Microsoft YaHei UI", 10))
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 23, "bold"), foreground="#182c49")
        style.configure("Sub.TLabel", foreground="#58687e")
        style.configure("TButton", font=("Microsoft YaHei UI", 10), padding=(12, 8))
        style.configure("Accent.TButton", background="#2563eb", foreground="white")
        style.map("Accent.TButton", background=[("active", "#1d4ed8"), ("disabled", "#9baecf")])
        style.configure("TRadiobutton", background="#f3f5f9", font=("Microsoft YaHei UI", 10))
        style.configure("Treeview", font=("Microsoft YaHei UI", 10), rowheight=30)
        style.configure("Treeview.Heading", font=("Microsoft YaHei UI", 10, "bold"))
        main = ttk.Frame(root, padding=26)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(3, weight=1)
        ttk.Label(main, text="AVIF / PNG / JXL 转 JPG", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(main, text="固定输出 1200 × 1500 像素（宽 × 高） · 4:5 竖图", style="Sub.TLabel").grid(row=1, column=0, sticky="w", pady=(5, 18))
        toolbar = ttk.Frame(main)
        toolbar.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        self.controls = []
        for text, command in [("添加图片", self.add_files), ("添加文件夹", self.add_folder), ("移除选中", self.remove_selected), ("清空列表", self.clear)]:
            button = ttk.Button(toolbar, text=text, command=command)
            button.pack(side="left", padx=(0, 8))
            self.controls.append(button)
        table = ttk.Frame(main)
        table.grid(row=3, column=0, sticky="nsew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(table, columns=("name", "status"), show="headings", selectmode="extended", height=8)
        self.tree.heading("name", text="图片名称")
        self.tree.heading("status", text="转换状态")
        self.tree.column("name", width=490, minwidth=250)
        self.tree.column("status", width=210, minwidth=150)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<Double-1>", self.show_details)
        options = ttk.Frame(main)
        options.grid(row=4, column=0, sticky="ew", pady=(18, 0))
        options.columnconfigure(1, weight=1)
        ttk.Label(options, text="画面处理").grid(row=0, column=0, sticky="w", padx=(0, 15))
        choices = ttk.Frame(options)
        choices.grid(row=0, column=1, columnspan=2, sticky="w")
        for text, value in [("居中裁剪 · 铺满画面", "crop"), ("完整保留 · 白边填充", "pad")]:
            radio = ttk.Radiobutton(choices, text=text, value=value, variable=self.mode)
            radio.pack(side="left", padx=(0, 18))
            self.controls.append(radio)
        ttk.Label(options, text="裁剪可能去除边缘内容；填充保留完整图片。两种方式均不拉伸变形。", style="Sub.TLabel").grid(row=1, column=1, columnspan=2, sticky="w", pady=(4, 12))
        ttk.Label(options, text="JPG 质量").grid(row=2, column=0, sticky="w")
        quality_box = ttk.Frame(options)
        quality_box.grid(row=2, column=1, columnspan=2, sticky="w")
        spin = ttk.Spinbox(quality_box, from_=1, to=100, textvariable=self.quality, width=6)
        spin.pack(side="left")
        self.controls.append(spin)
        ttk.Label(quality_box, text="  推荐 95，数值越高文件通常越大", style="Sub.TLabel").pack(side="left")
        ttk.Label(options, text="保存位置").grid(row=3, column=0, sticky="w", pady=(14, 0))
        entry = ttk.Entry(options, textvariable=self.output)
        entry.grid(row=3, column=1, sticky="ew", pady=(14, 0), padx=(0, 8))
        browse = ttk.Button(options, text="选择文件夹", command=self.choose_output)
        browse.grid(row=3, column=2, pady=(14, 0))
        self.controls.extend([entry, browse])
        ttk.Label(main, text="保留原文件 · 重名自动编号 · 透明区域转白色 · 动态 AVIF / PNG 仅取首帧", style="Sub.TLabel").grid(row=5, column=0, sticky="w", pady=(12, 12))
        self.progress = ttk.Progressbar(main, mode="determinate")
        self.progress.grid(row=6, column=0, sticky="ew")
        ttk.Label(main, textvariable=self.status, wraplength=780).grid(row=7, column=0, sticky="w", pady=(8, 12))
        footer = ttk.Frame(main)
        footer.grid(row=8, column=0, sticky="ew")
        self.start_button = ttk.Button(footer, text="开始批量转换", style="Accent.TButton", command=self.start)
        self.start_button.pack(side="left")
        self.cancel_button = ttk.Button(footer, text="停止", command=self.cancel, state="disabled")
        self.cancel_button.pack(side="left", padx=10)
        ttk.Button(footer, text="打开输出文件夹", command=self.open_output).pack(side="right")
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.poll)

    def add_paths(self, paths):
        if self.running:
            return
        known = {str(p).casefold() for p in self.files}
        for raw in paths:
            path = Path(raw).resolve()
            key = str(path).casefold()
            if path.suffix.lower() in (".avif", ".png", ".jxl") and path.is_file() and key not in known:
                self.files.append(path)
                known.add(key)
                self.tree.insert("", "end", values=(path.name, "等待转换"), tags=(str(path),))
        if self.files and not self.output.get():
            self.output.set(str(self.files[0].parent / "JPG_1200x1500"))
        self.status.set(f"已添加 {len(self.files)} 张图片（支持 AVIF / PNG / JXL）。双击列表项可查看路径或错误详情。")

    def add_files(self):
        self.add_paths(filedialog.askopenfilenames(title="选择 AVIF、PNG 或 JXL 图片", filetypes=[("AVIF / PNG / JXL 图片", ("*.avif", "*.png", "*.jxl")), ("AVIF 图片", "*.avif"), ("PNG 图片", "*.png"), ("JXL 图片", "*.jxl"), ("所有文件", "*.*")]))

    def add_folder(self):
        folder = filedialog.askdirectory(title="添加文件夹中的 AVIF / PNG / JXL 图片（不含子文件夹）")
        if folder:
            try:
                self.add_paths(sorted(Path(folder).iterdir()))
            except OSError as exc:
                messagebox.showerror("无法读取文件夹", str(exc))

    def remove_selected(self):
        if self.running:
            return
        for item in self.tree.selection():
            self.tree.delete(item)
        self.files = [Path(self.tree.item(item, "tags")[0]) for item in self.tree.get_children()]
        self.status.set(f"已添加 {len(self.files)} 张图片（支持 AVIF / PNG / JXL）。")

    def clear(self):
        if self.running:
            return
        self.tree.delete(*self.tree.get_children())
        self.files.clear()
        self.progress["value"] = 0
        self.status.set("列表已清空，请添加 AVIF、PNG 或 JXL 图片。")

    def choose_output(self):
        folder = filedialog.askdirectory(title="选择 JPG 保存位置")
        if folder:
            self.output.set(folder)

    def show_details(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            values = self.tree.item(item, "values")
            messagebox.showinfo("图片详情", f"{self.tree.item(item, 'tags')[0]}\n\n{values[1]}")

    def start(self):
        if self.running:
            return
        if not self.files:
            messagebox.showinfo("请先添加图片", "选择一张或多张 AVIF、PNG 或 JXL 图片后再开始转换。")
            return
        try:
            quality = self.quality.get()
            if not 1 <= quality <= 100:
                raise ValueError()
        except (tk.TclError, ValueError):
            messagebox.showerror("质量设置无效", "请输入 1 到 100 之间的整数。")
            return
        if not self.output.get().strip():
            messagebox.showerror("请选择保存位置", "请填写或选择 JPG 输出文件夹。")
            return
        destination = Path(self.output.get().strip()).expanduser().resolve()
        try:
            destination.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("无法创建输出文件夹", str(exc))
            return
        self.output.set(str(destination))
        self.running = True
        self.stop.clear()
        for control in self.controls + [self.start_button]:
            control.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        items = list(zip(self.tree.get_children(), self.files))
        for item, path in items:
            self.tree.set(item, "status", "等待转换")
        self.progress.configure(maximum=len(items), value=0)
        self.status.set("正在转换，请稍候……")
        threading.Thread(target=self.worker, args=(items, destination, self.mode.get(), quality), daemon=True).start()

    def worker(self, items, destination, mode, quality):
        succeeded = failed = 0
        for item, path in items:
            if self.stop.is_set():
                break
            self.events.put(("working", item, path.name))
            try:
                result = convert_image(path, destination, mode, quality)
                succeeded += 1
                self.events.put(("result", item, f"完成：{result.name}"))
            except Exception as exc:
                failed += 1
                self.events.put(("result", item, f"失败：{exc}"))
        self.events.put(("done", succeeded, failed, len(items) - succeeded - failed))

    def poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "working":
                    self.tree.set(event[1], "status", "正在转换……")
                    self.tree.see(event[1])
                    self.status.set(f"正在转换：{event[2]}")
                elif event[0] == "result":
                    self.tree.set(event[1], "status", event[2])
                    self.progress["value"] += 1
                else:
                    self.running = False
                    for control in self.controls + [self.start_button]:
                        control.configure(state="normal")
                    self.cancel_button.configure(state="disabled")
                    self.status.set(f"处理结束：成功 {event[1]} 张，失败 {event[2]} 张，未处理 {event[3]} 张。" + (" 双击失败项可查看原因。" if event[2] else ""))
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def cancel(self):
        self.stop.set()
        self.cancel_button.configure(state="disabled")
        self.status.set("将在当前图片转换完成后停止……")

    def open_output(self):
        folder = Path(self.output.get()) if self.output.get() else None
        if not folder or not folder.is_dir():
            messagebox.showinfo("输出文件夹尚未创建", "请先选择保存位置或完成一次转换。")
            return
        try:
            os.startfile(str(folder))
        except OSError as exc:
            messagebox.showerror("无法打开文件夹", str(exc))

    def close(self):
        if self.running:
            messagebox.showinfo("正在转换", "请先点击“停止”，等待当前图片处理完成后再关闭。")
            return
        self.root.destroy()


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    app = ConverterApp(root)
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        root.withdraw()
        from selftest import run
        run(root, app, Path(sys.argv[2]))
        return
    root.mainloop()


if __name__ == "__main__":
    main()
