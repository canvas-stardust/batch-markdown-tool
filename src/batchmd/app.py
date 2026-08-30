from __future__ import annotations

import os
import queue
import shutil
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .core import (
    APP_VERSION,
    SUPPORTED_EXTENSIONS,
    BatchConverter,
    ConversionResult,
    PreflightLevel,
    collect_files,
    create_share_package,
    inspect_file,
    merge_markdown_files,
    timestamped_result_folder,
    write_conversion_report,
)


COLORS = {
    "ink": "#18323B",
    "muted": "#62757B",
    "paper": "#F4F0E8",
    "card": "#FFFCF6",
    "line": "#D8D2C7",
    "teal": "#0C766E",
    "teal_dark": "#075D57",
    "coral": "#E86A4A",
    "ok": "#2A7C58",
    "warning": "#B16A15",
    "error": "#B43D3D",
    "white": "#FFFFFF",
}

CATEGORY_EXTENSIONS = {
    "Word": {".docx"},
    "PDF": {".pdf"},
    "PowerPoint": {".pptx"},
    "Excel": {".xlsx", ".xls"},
    "网页/文本": {".html", ".htm", ".csv", ".json", ".xml", ".txt"},
    "其他": {".epub", ".msg", ".ipynb"},
}


@dataclass
class FileRow:
    path: Path
    tree_id: str
    result: ConversionResult | None = None


def readable_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


class BatchMarkdownApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"批量转 Markdown · {APP_VERSION}")
        self.geometry("1180x760")
        self.minsize(980, 680)
        self.configure(bg=COLORS["paper"])

        self.rows: dict[str, FileRow] = {}
        self.path_keys: set[str] = set()
        self.result_root: Path | None = None
        self.events: queue.Queue[tuple] = queue.Queue()
        self.cancel_event = threading.Event()
        self.running = False

        self.output_parent = tk.StringVar(value=str(Path.cwd() / "输出"))
        self.include_subfolders = tk.BooleanVar(value=True)
        self.category_vars = {
            name: tk.BooleanVar(value=name in {"Word", "PDF", "PowerPoint", "Excel"})
            for name in CATEGORY_EXTENSIONS
        }

        self._configure_style()
        self._build_ui()
        self.after(120, self._poll_events)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=COLORS["card"],
            fieldbackground=COLORS["card"],
            foreground=COLORS["ink"],
            rowheight=31,
            borderwidth=0,
            font=("Microsoft YaHei UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background="#E7E1D6",
            foreground=COLORS["ink"],
            relief="flat",
            font=("Microsoft YaHei UI", 9, "bold"),
        )
        style.map("Treeview", background=[("selected", "#CFE4DF")], foreground=[("selected", COLORS["ink"])])
        style.configure(
            "Accent.TButton",
            background=COLORS["teal"],
            foreground=COLORS["white"],
            borderwidth=0,
            padding=(16, 9),
            font=("Microsoft YaHei UI", 10, "bold"),
        )
        style.map("Accent.TButton", background=[("active", COLORS["teal_dark"]), ("disabled", "#A9B8B5")])
        style.configure(
            "Quiet.TButton",
            background=COLORS["card"],
            foreground=COLORS["ink"],
            bordercolor=COLORS["line"],
            padding=(12, 8),
            font=("Microsoft YaHei UI", 9),
        )
        style.configure(
            "Horizontal.TProgressbar",
            troughcolor="#DED8CD",
            background=COLORS["coral"],
            borderwidth=0,
            thickness=10,
        )

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg=COLORS["ink"], height=105)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text="PAPER MILL  /  批量转 Markdown",
            bg=COLORS["ink"],
            fg=COLORS["white"],
            font=("Georgia", 21, "bold"),
        ).pack(anchor="w", padx=30, pady=(21, 2))
        tk.Label(
            header,
            text="离线转换 · 集中 MD · 附件分仓 · 可追踪报错",
            bg=COLORS["ink"],
            fg="#BFD2D2",
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", padx=31)
        tk.Label(
            header,
            text="LOCAL / OFFLINE",
            bg=COLORS["coral"],
            fg=COLORS["white"],
            padx=10,
            pady=4,
            font=("Microsoft YaHei UI", 8, "bold"),
        ).place(relx=1.0, x=-30, y=31, anchor="ne")

        body = tk.Frame(self, bg=COLORS["paper"])
        body.pack(fill="both", expand=True, padx=26, pady=18)

        top = tk.Frame(body, bg=COLORS["paper"])
        top.pack(fill="x", pady=(0, 12))
        ttk.Button(top, text="＋ 添加文件", style="Accent.TButton", command=self._add_files).pack(side="left")
        ttk.Button(top, text="▣ 添加文件夹", style="Quiet.TButton", command=self._add_folder).pack(side="left", padx=8)
        ttk.Button(top, text="移除选中", style="Quiet.TButton", command=self._remove_selected).pack(side="left")
        ttk.Button(top, text="清空列表", style="Quiet.TButton", command=self._clear_rows).pack(side="left", padx=8)
        tk.Checkbutton(
            top,
            text="包含子文件夹",
            variable=self.include_subfolders,
            bg=COLORS["paper"],
            fg=COLORS["ink"],
            activebackground=COLORS["paper"],
            selectcolor=COLORS["card"],
            font=("Microsoft YaHei UI", 9),
        ).pack(side="right")

        filters = tk.Frame(body, bg=COLORS["card"], highlightbackground=COLORS["line"], highlightthickness=1)
        filters.pack(fill="x", pady=(0, 12))
        tk.Label(
            filters,
            text="转换类型",
            bg=COLORS["card"],
            fg=COLORS["ink"],
            font=("Microsoft YaHei UI", 10, "bold"),
        ).pack(side="left", padx=(15, 12), pady=10)
        for name, variable in self.category_vars.items():
            tk.Checkbutton(
                filters,
                text=name,
                variable=variable,
                command=self._refresh_type_status,
                bg=COLORS["card"],
                fg=COLORS["ink"],
                activebackground=COLORS["card"],
                selectcolor=COLORS["card"],
                font=("Microsoft YaHei UI", 9),
            ).pack(side="left", padx=5)
        tk.Label(
            filters,
            text="文件可多选；红色文件不会进入转换",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=("Microsoft YaHei UI", 8),
        ).pack(side="right", padx=15)

        table_frame = tk.Frame(body, bg=COLORS["card"], highlightbackground=COLORS["line"], highlightthickness=1)
        table_frame.pack(fill="both", expand=True)
        columns = ("name", "type", "size", "status", "message")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="extended")
        headings = {"name": "文件名", "type": "类型", "size": "大小", "status": "状态", "message": "说明"}
        widths = {"name": 280, "type": 105, "size": 85, "status": 120, "message": 430}
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], minwidth=70, anchor="w")
        self.tree.tag_configure("ok", foreground=COLORS["ok"])
        self.tree.tag_configure("warning", foreground=COLORS["warning"])
        self.tree.tag_configure("error", foreground=COLORS["error"])
        self.tree.tag_configure("disabled", foreground="#8D9898")
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self._show_row_detail)
        self.tree.bind("<Control-a>", self._select_all_rows)

        output = tk.Frame(body, bg=COLORS["paper"])
        output.pack(fill="x", pady=(14, 8))
        tk.Label(output, text="输出到", bg=COLORS["paper"], fg=COLORS["ink"], font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        tk.Entry(
            output,
            textvariable=self.output_parent,
            bg=COLORS["card"],
            fg=COLORS["ink"],
            relief="solid",
            bd=1,
            font=("Microsoft YaHei UI", 9),
        ).pack(side="left", fill="x", expand=True, padx=9, ipady=7)
        ttk.Button(output, text="浏览", style="Quiet.TButton", command=self._choose_output).pack(side="left")

        actions = tk.Frame(body, bg=COLORS["paper"])
        actions.pack(fill="x")
        self.start_button = ttk.Button(actions, text="开始转换", style="Accent.TButton", command=self._start_conversion)
        self.start_button.pack(side="left")
        self.cancel_button = ttk.Button(actions, text="取消", style="Quiet.TButton", command=self._cancel, state="disabled")
        self.cancel_button.pack(side="left", padx=8)
        self.open_button = ttk.Button(actions, text="打开 MD 目录", style="Quiet.TButton", command=self._open_md_dir, state="disabled")
        self.open_button.pack(side="left", padx=(16, 0))
        self.copy_button = ttk.Button(actions, text="复制所选 MD", style="Quiet.TButton", command=self._copy_selected_md, state="disabled")
        self.copy_button.pack(side="left", padx=8)
        self.share_button = ttk.Button(actions, text="生成分享包", style="Quiet.TButton", command=self._share_selected, state="disabled")
        self.share_button.pack(side="left")
        self.merge_button = ttk.Button(actions, text="合并所选 MD", style="Quiet.TButton", command=self._merge_selected, state="disabled")
        self.merge_button.pack(side="left", padx=8)

        self.progress = ttk.Progressbar(actions, mode="determinate", length=155)
        self.progress.pack(side="right", padx=(10, 0))
        self.status_label = tk.Label(
            actions,
            text="等待添加文件",
            bg=COLORS["paper"],
            fg=COLORS["muted"],
            font=("Microsoft YaHei UI", 9),
        )
        self.status_label.pack(side="right")

    def _selected_extensions(self) -> set[str]:
        selected: set[str] = set()
        for name, variable in self.category_vars.items():
            if variable.get():
                selected.update(CATEGORY_EXTENSIONS[name])
        return selected

    def _add_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="选择要转换的文件（可多选）",
            filetypes=[("支持的文件", " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS)), ("所有文件", "*.*")],
        )
        self._add_paths(Path(path) for path in paths)

    def _add_folder(self) -> None:
        folder = filedialog.askdirectory(title="选择待转换文件夹")
        if not folder:
            return
        files = collect_files([Path(folder)], self._selected_extensions(), self.include_subfolders.get())
        self._add_paths(files)

    def _add_paths(self, paths) -> None:
        added = 0
        for path in paths:
            path = Path(path).resolve()
            key = str(path).casefold()
            if key in self.path_keys:
                continue
            check = inspect_file(path)
            extension = path.suffix.lower()
            enabled = extension in self._selected_extensions()
            if not enabled and check.can_convert:
                status, message, tag = "未选择类型", "请勾选对应的转换类型。", "disabled"
            else:
                status, message, tag = self._display_check(check)
            item = self.tree.insert(
                "",
                "end",
                values=(path.name, SUPPORTED_EXTENSIONS.get(extension, extension or "未知"), readable_size(path.stat().st_size if path.exists() else 0), status, message),
                tags=(tag,),
            )
            self.rows[item] = FileRow(path, item)
            self.path_keys.add(key)
            added += 1
        self._update_summary(f"已添加 {added} 个文件")

    @staticmethod
    def _display_check(check):
        if check.level == PreflightLevel.ERROR:
            return "无法转换", check.message, "error"
        if check.level == PreflightLevel.WARNING:
            return "可以转换·警告", check.message, "warning"
        return "可以转换", check.message, "ok"

    def _refresh_type_status(self) -> None:
        enabled_extensions = self._selected_extensions()
        for item, row in self.rows.items():
            check = inspect_file(row.path)
            if row.path.suffix.lower() not in enabled_extensions and check.can_convert:
                values = list(self.tree.item(item, "values"))
                values[3:5] = ["未选择类型", "请勾选对应的转换类型。"]
                self.tree.item(item, values=values, tags=("disabled",))
            else:
                status, message, tag = self._display_check(check)
                values = list(self.tree.item(item, "values"))
                values[3:5] = [status, message]
                self.tree.item(item, values=values, tags=(tag,))
        self._update_summary()

    def _remove_selected(self) -> None:
        if self.running:
            return
        for item in self.tree.selection():
            row = self.rows.pop(item, None)
            if row:
                self.path_keys.discard(str(row.path).casefold())
            self.tree.delete(item)
        self._update_summary()

    def _clear_rows(self) -> None:
        if self.running:
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.rows.clear()
        self.path_keys.clear()
        self._update_summary("列表已清空")

    def _choose_output(self) -> None:
        folder = filedialog.askdirectory(title="选择输出位置")
        if folder:
            self.output_parent.set(folder)

    def _eligible_rows(self) -> list[FileRow]:
        enabled = self._selected_extensions()
        return [
            row for row in self.rows.values()
            if row.path.suffix.lower() in enabled and inspect_file(row.path).can_convert
        ]

    def _start_conversion(self) -> None:
        eligible = self._eligible_rows()
        if not eligible:
            messagebox.showwarning("没有可转换文件", "请添加文件、勾选对应类型，并处理红色错误后再试。")
            return
        output = Path(self.output_parent.get().strip())
        try:
            output.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("输出目录不可用", f"无法创建输出目录：\n{exc}")
            return
        self.result_root = timestamped_result_folder(output)
        self.running = True
        self.cancel_event.clear()
        self.progress.configure(maximum=len(eligible), value=0)
        self.start_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.status_label.configure(text=f"正在准备转换 0 / {len(eligible)}")
        thread = threading.Thread(target=self._conversion_worker, args=(eligible, self.result_root), daemon=True)
        thread.start()

    def _conversion_worker(self, rows: list[FileRow], result_root: Path) -> None:
        results: list[ConversionResult] = []
        existing_names: set[str] = set()
        try:
            converter = BatchConverter()
            for index, row in enumerate(rows, start=1):
                if self.cancel_event.is_set():
                    break
                self.events.put(("working", row.tree_id, index, len(rows)))
                result = converter.convert_one(row.path, result_root, existing_names)
                row.result = result
                results.append(result)
                self.events.put(("result", row.tree_id, result, index, len(rows)))
            write_conversion_report(result_root, results)
            self.events.put(("done", results, self.cancel_event.is_set()))
        except Exception as exc:
            self.events.put(("fatal", str(exc)))

    def _poll_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "working":
                    _, item, index, total = event
                    values = list(self.tree.item(item, "values"))
                    values[3:5] = ["转换中", "正在处理……"]
                    self.tree.item(item, values=values, tags=("warning",))
                    self.status_label.configure(text=f"正在转换 {index} / {total}")
                elif kind == "result":
                    _, item, result, index, _ = event
                    values = list(self.tree.item(item, "values"))
                    values[3:5] = [result.status, result.message]
                    tag = "ok" if result.status == "成功" else "warning" if "成功" in result.status else "error"
                    self.tree.item(item, values=values, tags=(tag,))
                    self.progress.configure(value=index)
                elif kind == "done":
                    _, results, cancelled = event
                    self._finish_conversion(results, cancelled)
                elif kind == "fatal":
                    self._finish_fatal(event[1])
        except queue.Empty:
            pass
        self.after(120, self._poll_events)

    def _finish_conversion(self, results: list[ConversionResult], cancelled: bool) -> None:
        self.running = False
        self.start_button.configure(state="normal")
        self.cancel_button.configure(state="disabled")
        for button in (self.open_button, self.copy_button, self.share_button, self.merge_button):
            button.configure(state="normal")
        success = sum("成功" in result.status for result in results)
        failed = sum(result.status == "失败" for result in results)
        prefix = "已取消；" if cancelled else "转换完成；"
        self.status_label.configure(text=f"{prefix}成功 {success}，失败 {failed}")
        messagebox.showinfo(
            "转换结果",
            f"{prefix}成功 {success} 个，失败 {failed} 个。\n\nMD 文件集中在：\n{self.result_root / '01_MD文档'}",
        )

    def _finish_fatal(self, error: str) -> None:
        self.running = False
        self.start_button.configure(state="normal")
        self.cancel_button.configure(state="disabled")
        self.status_label.configure(text="转换组件启动失败")
        messagebox.showerror("无法启动转换", f"{error}\n\n请重新解压完整绿色软件后重试。")

    def _cancel(self) -> None:
        self.cancel_event.set()
        self.cancel_button.configure(state="disabled")
        self.status_label.configure(text="将在当前文件完成后停止")

    def _successful_names(self) -> list[str]:
        selected = list(self.tree.selection()) or list(self.tree.get_children())
        names = []
        for item in selected:
            row = self.rows.get(item)
            if row and row.result and row.result.markdown_path:
                names.append(row.result.markdown_path.name)
        return names

    def _require_results(self) -> list[str]:
        names = self._successful_names()
        if not names:
            messagebox.showwarning("没有可用结果", "请在列表中选择已转换成功的文件。")
        return names

    def _open_md_dir(self) -> None:
        if self.result_root:
            os.startfile(self.result_root / "01_MD文档")

    def _copy_selected_md(self) -> None:
        names = self._require_results()
        if not names or not self.result_root:
            return
        destination = filedialog.askdirectory(title="选择复制位置")
        if not destination:
            return
        copied = 0
        for name in names:
            source = self.result_root / "01_MD文档" / name
            target = Path(destination) / name
            index = 2
            while target.exists():
                target = Path(destination) / f"{source.stem}_{index}{source.suffix}"
                index += 1
            shutil.copy2(source, target)
            copied += 1
        messagebox.showinfo("复制完成", f"已复制 {copied} 个 Markdown 文件。")

    def _share_selected(self) -> None:
        names = self._require_results()
        if not names or not self.result_root:
            return
        target = filedialog.asksaveasfilename(
            title="保存完整分享包",
            defaultextension=".zip",
            initialfile="选中文档_分享包.zip",
            filetypes=[("ZIP 压缩包", "*.zip")],
        )
        if target:
            create_share_package(self.result_root, names, Path(target))
            messagebox.showinfo("分享包已生成", f"已包含 {len(names)} 个 MD 及其对应附件。")

    def _merge_selected(self) -> None:
        names = self._require_results()
        if not names or not self.result_root:
            return
        target = filedialog.asksaveasfilename(
            title="保存合并文档",
            defaultextension=".md",
            initialfile="合并文档.md",
            filetypes=[("Markdown", "*.md")],
        )
        if target:
            merge_markdown_files(self.result_root, names, Path(target))
            messagebox.showinfo("合并完成", f"已合并 {len(names)} 个 Markdown 文件。")

    def _show_row_detail(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        row = self.rows[selected[0]]
        check = inspect_file(row.path)
        detail = f"文件：{row.path}\n\n状态：{check.message}"
        if check.suggestion:
            detail += f"\n\n建议：{check.suggestion}"
        if row.result:
            detail += f"\n\n转换结果：{row.result.message}"
        messagebox.showinfo("文件详情", detail)

    def _select_all_rows(self, _event=None):
        self.tree.selection_set(self.tree.get_children())
        return "break"

    def _update_summary(self, prefix: str = "") -> None:
        total = len(self.rows)
        eligible = len(self._eligible_rows())
        invalid = sum(not inspect_file(row.path).can_convert for row in self.rows.values())
        text = f"{prefix + ' · ' if prefix else ''}共 {total} 个，可转换 {eligible} 个，错误 {invalid} 个"
        self.status_label.configure(text=text)

    def _on_close(self) -> None:
        if self.running and not messagebox.askyesno("转换尚未结束", "确定退出吗？当前文件可能无法完成。"):
            return
        self.cancel_event.set()
        self.destroy()


def main() -> None:
    app = BatchMarkdownApp()
    app.mainloop()


if __name__ == "__main__":
    main()
