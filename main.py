#!/usr/bin/env python3
"""
FileBat 🗂️ — 文件批量处理工具 (Batch File Processor).

A CLI tool for batch renaming, copying, and moving files.
Rich terminal UI with live preview and undo support.
"""

import os
import shutil
import sys
from datetime import datetime

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.prompt import Prompt, Confirm
    from rich.align import Align
    from rich.text import Text
except ImportError:
    print("请先安装 rich:  pip3 install rich")
    sys.exit(1)

console = Console()


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

class BatchProcessor:
    """Handles all file operations isolated from the UI layer."""

    def __init__(self):
        self.history = []  # [(operation_type, [(old_path, new_path), ...]), ...]

    def preview_rename(self, files, prefix="", suffix="",
                       find="", replace="", number_start=None,
                       number_digits=2, number_pos="prefix"):
        """Generate (old_name, new_name) pairs without executing."""
        results = []
        for i, f in enumerate(files):
            name, ext = os.path.splitext(f)
            new = name
            if find:
                new = new.replace(find, replace)
            if number_start is not None:
                num = str(number_start + i).zfill(number_digits)
                if number_pos == "suffix":
                    new = new + "_" + num
                else:
                    new = num + "_" + new
            if prefix:
                new = prefix + new
            if suffix:
                new = new + suffix
            results.append((f, new + ext))
        return results

    def execute_rename(self, folder, preview_results):
        """Rename files. Returns undo list."""
        undo = []
        for old_name, new_name in preview_results:
            old_path = os.path.join(folder, old_name)
            new_path = os.path.join(folder, new_name)
            if old_name == new_name or not os.path.exists(old_path):
                continue
            base, ext = os.path.splitext(new_path)
            final_path = new_path
            counter = 0
            while os.path.exists(final_path):
                counter += 1
                final_path = f"{base}_{counter}{ext}" if counter > 1 else new_path
            os.rename(old_path, final_path)
            undo.append((final_path, old_path))
        self.history.append(("rename", undo))
        return undo

    def filter_files(self, files, extensions):
        """Filter files by extension list."""
        if not extensions:
            return files
        ext_set = {e.lower().lstrip(".") for e in extensions if e.strip(".")}
        return [f for f in files if os.path.splitext(f)[1].lower().lstrip(".") in ext_set]

    def execute_copy(self, src_folder, dst_folder, files):
        """Copy files. Returns undo list."""
        os.makedirs(dst_folder, exist_ok=True)
        undo = []
        for f in files:
            src = os.path.join(src_folder, f)
            dst = os.path.join(dst_folder, f)
            shutil.copy2(src, dst)
            undo.append((dst, "copy"))
        self.history.append(("copy", undo))
        return undo

    def execute_move(self, src_folder, dst_folder, files):
        """Move files. Returns undo list."""
        os.makedirs(dst_folder, exist_ok=True)
        undo = []
        for f in files:
            src = os.path.join(src_folder, f)
            dst = os.path.join(dst_folder, f)
            shutil.move(src, dst)
            undo.append((dst, src))
        self.history.append(("move", undo))
        return undo

    def undo_last(self):
        """Undo the most recent operation."""
        if not self.history:
            return None
        op_type, items = self.history.pop()
        if op_type == "rename":
            for new_path, old_path in items:
                if os.path.exists(new_path):
                    os.rename(new_path, old_path)
        elif op_type == "copy":
            for dst, _ in items:
                if os.path.exists(dst):
                    os.remove(dst)
        elif op_type == "move":
            for dst, src in items:
                if os.path.exists(dst):
                    shutil.move(dst, src)
        return op_type, len(items)


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

def get_folder(prompt="请输入文件夹路径"):
    while True:
        path = Prompt.ask(prompt, default=".")
        path = os.path.expanduser(path)
        if os.path.isdir(path):
            return path
        console.print(f"[red]不是有效的文件夹: {path}[/red]")


def list_files(folder):
    try:
        return sorted(f for f in os.listdir(folder)
                      if os.path.isfile(os.path.join(folder, f)))
    except OSError:
        return []


def show_preview_table(results, title="预览"):
    table = Table(title=title, show_lines=False)
    table.add_column("#", style="dim", width=4)
    table.add_column("原名", style="yellow", max_width=40)
    table.add_column("→ 新名", style="green", max_width=40)
    for i, (old, new) in enumerate(results, 1):
        changed = old != new
        table.add_row(str(i), old, new if changed else "[dim](无变化)[/dim]")
    console.print(table)


def menu_rename(folder, files, proc):
    console.print(Panel("📝  [bold]批量重命名[/bold]", style="blue"))
    console.print(f"[dim]文件夹: {folder}  |  文件数: {len(files)}[/dim]\n")

    prefix = Prompt.ask("添加前缀 (留空跳过)", default="")
    suffix = Prompt.ask("添加后缀 (留空跳过)", default="")
    find = Prompt.ask("查找内容 (留空跳过)", default="")
    replace = "" if not find else Prompt.ask("替换为", default="")
    add_num = Confirm.ask("添加序号编号？", default=False)
    num_start = 1
    num_digits = 2
    num_pos = "prefix"
    if add_num:
        num_start = int(Prompt.ask("  起始编号", default="1"))
        num_digits = int(Prompt.ask("  位数（如 3 = 001）", default="2"))
        num_pos = Prompt.ask("  位置 prefix/suffix", choices=["prefix", "suffix"], default="prefix")

    results = proc.preview_rename(
        files, prefix, suffix, find, replace,
        num_start if add_num else None, num_digits, num_pos,
    )
    changed = sum(1 for o, n in results if o != n)
    show_preview_table(results, f"重命名预览 — {changed}/{len(files)} 个文件将被修改")

    if not changed:
        console.print("[yellow]没有文件需要重命名[/yellow]")
        return

    if not Confirm.ask(f"\n确认重命名 [bold]{changed}[/bold] 个文件？", default=False):
        console.print("[dim]已取消[/dim]")
        return

    undo = proc.execute_rename(folder, results)
    console.print(f"[green]✅ 重命名完成: {len(undo)} 个文件[/green]")


def menu_copymove(folder, files, proc):
    console.print(Panel("📁 [bold]批量复制 / 移动[/bold]", style="blue"))
    console.print(f"[dim]源文件夹: {folder}  |  文件数: {len(files)}[/dim]\n")

    ext_input = Prompt.ask("文件类型筛选（如 jpg,png，留空=全部）", default="")
    exts = [e.strip() for e in ext_input.split(",") if e.strip()]
    filtered = proc.filter_files(files, exts)

    if exts:
        console.print(f"[dim]筛选结果: {len(filtered)}/{len(files)} 个文件匹配[/dim]")
    else:
        console.print(f"[dim]文件数: {len(filtered)}[/dim]")

    if not filtered:
        console.print("[yellow]没有匹配的文件[/yellow]")
        return

    # Show filtered files in a compact table
    table = Table(title=f"匹配文件 ({len(filtered)})")
    table.add_column("#", style="dim", width=4)
    table.add_column("文件名", style="yellow", max_width=50)
    for i, f in enumerate(filtered[:50], 1):
        table.add_row(str(i), f)
    if len(filtered) > 50:
        table.add_row("...", f"[dim]还有 {len(filtered) - 50} 个文件[/dim]")
    console.print(table)

    action = Prompt.ask("操作类型", choices=["copy", "move"], default="copy")
    dst = get_folder("目标文件夹路径")

    if dst == folder:
        console.print("[red]目标文件夹不能与源文件夹相同[/red]")
        return

    label = "复制" if action == "copy" else "移动"
    if not Confirm.ask(f"确认 {label} [bold]{len(filtered)}[/bold] 个文件到 [bold]{dst}[/bold]？", default=False):
        console.print("[dim]已取消[/dim]")
        return

    if action == "copy":
        proc.execute_copy(folder, dst, filtered)
    else:
        proc.execute_move(folder, dst, filtered)
    console.print(f"[green]✅ {label}完成: {len(filtered)} 个文件[/green]")


def menu_undo(proc):
    result = proc.undo_last()
    if result is None:
        console.print("[yellow]没有可以撤销的操作[/yellow]")
        return
    op_type, count = result
    labels = {"rename": "重命名", "copy": "复制", "move": "移动"}
    console.print(f"[green]✅ 已撤销上一步 {labels.get(op_type, op_type)} 操作 ({count} 个文件)[/green]")


def menu_info(folder, files, proc):
    console.print(Panel("ℹ️  [bold]当前状态[/bold]", style="blue"))
    console.print(f"  文件夹: [bold]{folder}[/bold]")
    console.print(f"  文件数: [bold]{len(files)}[/bold]")
    console.print(f"  可撤销操作: [bold]{len(proc.history)}[/bold] 次")
    # File type breakdown
    if files:
        from collections import Counter
        exts = Counter(os.path.splitext(f)[1].lower() or "(无扩展名)" for f in files)
        console.print("\n  文件类型分布:")
        for ext, count in exts.most_common(10):
            console.print(f"    [dim]{ext:>12}[/dim]: {count}")


def main():
    console.clear()
    console.print(Align.center(
        Text("FileBat 🗂️", style="bold blue")
        + Text("\n文件批量处理工具", style="dim")
    ))
    console.print()

    proc = BatchProcessor()
    folder = get_folder()
    files = list_files(folder)

    if not files:
        console.print("[yellow]文件夹中没有文件[/yellow]")
        sys.exit(0)

    while True:
        console.print()
        console.print("[bold]选择操作:[/bold]")
        console.print("  [1] 📝 批量重命名")
        console.print("  [2] 📁 批量复制/移动")
        console.print("  [3] ↩️  撤销上一步")
        console.print("  [4] 📂 切换文件夹")
        console.print("  [5] ℹ️  查看状态")
        console.print("  [6] 🚪 退出")
        choice = Prompt.ask("", choices=["1", "2", "3", "4", "5", "6"], default="1")

        console.print()
        if choice == "1":
            menu_rename(folder, files, proc)
            files = list_files(folder)
        elif choice == "2":
            menu_copymove(folder, files, proc)
            files = list_files(folder)
        elif choice == "3":
            menu_undo(proc)
            files = list_files(folder)
        elif choice == "4":
            folder = get_folder()
            files = list_files(folder)
            console.print(f"[green]已切换到: {folder} ({len(files)} 个文件)[/green]")
        elif choice == "5":
            menu_info(folder, files, proc)
        elif choice == "6":
            console.print("[dim]再见！[/dim]")
            break


if __name__ == "__main__":
    main()
