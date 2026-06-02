"""
C盘清理工具 - 图形界面
tkinter 实现，简洁直观
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading

from scanner import scan_all, SCAN_TASKS, format_size, is_admin
from cleaner import clean_all


# 颜色主题
COLORS = {
    'bg': '#f0f2f5',
    'card': '#ffffff',
    'primary': '#1890ff',
    'primary_hover': '#096dd9',
    'success': '#52c41a',
    'warning': '#faad14',
    'danger': '#ff4d4f',
    'text': '#1f1f1f',
    'text_secondary': '#8c8c8c',
    'border': '#e8e8e8',
}


class CdriveCleanerUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('C盘清理工具')
        self.root.geometry('780x620')
        self.root.minsize(700, 550)
        self.root.configure(bg=COLORS['bg'])

        self.center_window()

        # 状态变量
        self.scan_results = None
        self.is_scanning = False
        self.is_cleaning = False
        self.check_vars = {}
        self.cat_labels = {}

        self.build_ui()
        self.root.protocol('WM_DELETE_WINDOW', self.on_close)

        # 默认全选
        for var in self.check_vars.values():
            var.set(True)

        self.check_admin_status()

    def center_window(self):
        self.root.update_idletasks()
        w, h = 780, 620
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f'{w}x{h}+{(sw-w)//2}+{(sh-h)//2}')

    def check_admin_status(self):
        if not is_admin():
            self.status_var.set('⚠️ 非管理员模式，部分清理功能受限（建议右键"以管理员身份运行"）')

    def build_ui(self):
        # ====== 顶部标题 ======
        header = tk.Frame(self.root, bg=COLORS['bg'])
        header.pack(fill='x', padx=24, pady=(20, 8))

        tk.Label(header, text='\U0001f9f9 C盘清理工具',
                 font=('Microsoft YaHei UI', 22, 'bold'),
                 bg=COLORS['bg'], fg=COLORS['text'], anchor='w').pack(anchor='w')
        tk.Label(header, text='扫描并清理C盘垃圾文件、临时文件、缓存和程序残留',
                 font=('Microsoft YaHei UI', 11),
                 bg=COLORS['bg'], fg=COLORS['text_secondary'], anchor='w').pack(anchor='w', pady=(2, 0))

        # ====== 操作按钮行 ======
        action_frame = tk.Frame(self.root, bg=COLORS['bg'])
        action_frame.pack(fill='x', padx=24, pady=(12, 4))

        btn_frame = tk.Frame(action_frame, bg=COLORS['bg'])
        btn_frame.pack(side='left')

        self.scan_btn = tk.Button(btn_frame, text='\U0001f50d 开始扫描',
                                  font=('Microsoft YaHei UI', 11, 'bold'),
                                  bg=COLORS['primary'], fg='white',
                                  padx=20, pady=6, relief='flat', borderwidth=0,
                                  cursor='hand2', command=self.start_scan)
        self.scan_btn.pack(side='left', padx=(0, 8))

        self.clean_btn = tk.Button(btn_frame, text='\U0001f5d1️ 开始清理',
                                   font=('Microsoft YaHei UI', 11, 'bold'),
                                   bg=COLORS['danger'], fg='white',
                                   padx=20, pady=6, relief='flat', borderwidth=0,
                                   cursor='hand2', state='disabled', command=self.start_clean)
        self.clean_btn.pack(side='left', padx=(0, 8))

        sel_frame = tk.Frame(action_frame, bg=COLORS['bg'])
        sel_frame.pack(side='right')

        tk.Button(sel_frame, text='✅ 全选', font=('Microsoft YaHei UI', 9),
                  bg=COLORS['card'], fg=COLORS['text'], padx=12, pady=3,
                  relief='flat', borderwidth=1, cursor='hand2',
                  command=self.select_all).pack(side='left', padx=(0, 4))
        tk.Button(sel_frame, text='❌ 取消全选', font=('Microsoft YaHei UI', 9),
                  bg=COLORS['card'], fg=COLORS['text'], padx=12, pady=3,
                  relief='flat', borderwidth=1, cursor='hand2',
                  command=self.deselect_all).pack(side='left')

        # ====== 滚动区域 ======
        main_container = tk.Frame(self.root, bg=COLORS['bg'])
        main_container.pack(fill='both', expand=True, padx=24, pady=(8, 8))

        canvas = tk.Canvas(main_container, bg=COLORS['bg'], highlightthickness=0)
        scrollbar = tk.Scrollbar(main_container, orient='vertical', command=canvas.yview)
        self.scroll_frame = tk.Frame(canvas, bg=COLORS['bg'])

        self.scroll_frame.bind('<Configure>',
                               lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.create_window((0, 0), window=self.scroll_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        def on_mousewheel(event):
            canvas.yview_scroll(-1 * (event.delta // 120), 'units')
        canvas.bind_all('<MouseWheel>', on_mousewheel)

        # ====== 列表标题行 ======
        hr = tk.Frame(self.scroll_frame, bg=COLORS['card'],
                      highlightbackground=COLORS['border'], highlightthickness=1)
        hr.pack(fill='x', pady=(0, 1))
        tk.Label(hr, text='', width=3, bg=COLORS['card']).pack(side='left')
        tk.Label(hr, text='清理项目', font=('Microsoft YaHei UI', 10, 'bold'),
                 bg=COLORS['card'], fg=COLORS['text'], anchor='w', width=30
                 ).pack(side='left', padx=8, pady=6)
        tk.Label(hr, text='文件数', font=('Microsoft YaHei UI', 10, 'bold'),
                 bg=COLORS['card'], fg=COLORS['text'], anchor='e', width=10
                 ).pack(side='left', pady=6)
        tk.Label(hr, text='占用空间', font=('Microsoft YaHei UI', 10, 'bold'),
                 bg=COLORS['card'], fg=COLORS['text'], anchor='e', width=12
                 ).pack(side='left', pady=6)
        tk.Label(hr, text='状态', font=('Microsoft YaHei UI', 10, 'bold'),
                 bg=COLORS['card'], fg=COLORS['text'], anchor='w', width=10
                 ).pack(side='left', pady=6)

        # ====== 分类列表项 ======
        for cat_id, display_name, _, need_admin in SCAN_TASKS:
            row = tk.Frame(self.scroll_frame, bg=COLORS['card'],
                           highlightbackground=COLORS['border'], highlightthickness=1)
            row.pack(fill='x', pady=(0, 1))

            var = tk.BooleanVar(value=True)
            self.check_vars[cat_id] = var

            cb = tk.Checkbutton(row, variable=var, bg=COLORS['card'],
                                activebackground=COLORS['card'], cursor='hand2')
            cb.pack(side='left')

            name = display_name + (' ⚠️' if need_admin else '')
            tk.Label(row, text=name, font=('Microsoft YaHei UI', 10),
                     bg=COLORS['card'], fg=COLORS['text'], anchor='w', width=34
                     ).pack(side='left', padx=4, pady=8)

            cnt_lbl = tk.Label(row, text='-', font=('Microsoft YaHei UI', 10),
                               bg=COLORS['card'], fg=COLORS['text_secondary'],
                               anchor='e', width=10)
            cnt_lbl.pack(side='left', pady=8)

            sz_lbl = tk.Label(row, text='', font=('Microsoft YaHei UI', 10, 'bold'),
                              bg=COLORS['card'], fg=COLORS['text_secondary'],
                              anchor='e', width=12)
            sz_lbl.pack(side='left', pady=8)

            st_lbl = tk.Label(row, text='', font=('Microsoft YaHei UI', 12),
                              bg=COLORS['card'], anchor='w', width=8)
            st_lbl.pack(side='left', pady=8)

            self.cat_labels[cat_id] = {
                'count': cnt_lbl, 'size': sz_lbl,
                'status': st_lbl, 'frame': row,
            }

        tk.Frame(self.scroll_frame, bg=COLORS['bg'], height=10).pack(fill='x')

        # ====== 总计行 ======
        self.total_frame = tk.Frame(self.scroll_frame, bg=COLORS['bg'])
        self.total_frame.pack(fill='x', pady=(4, 0))
        self.total_count_label = tk.Label(self.total_frame, text='总计: 0 个文件',
                                          font=('Microsoft YaHei UI', 11),
                                          bg=COLORS['bg'], fg=COLORS['text'], anchor='w')
        self.total_count_label.pack(side='left', padx=28)
        self.total_size_label = tk.Label(self.total_frame, text='0 B',
                                         font=('Microsoft YaHei UI', 14, 'bold'),
                                         bg=COLORS['bg'], fg=COLORS['primary'], anchor='e')
        self.total_size_label.pack(side='right', padx=28)

        # ====== 底部状态栏 ======
        bottom = tk.Frame(self.root, bg=COLORS['card'],
                          highlightbackground=COLORS['border'], highlightthickness=1)
        bottom.pack(fill='x', side='bottom')
        self.progress = ttk.Progressbar(bottom, mode='indeterminate', length=400)
        self.status_var = tk.StringVar(value='就绪 - 点击 "开始扫描" 分析C盘垃圾文件')
        tk.Label(bottom, textvariable=self.status_var, font=('Microsoft YaHei UI', 10),
                 bg=COLORS['card'], fg=COLORS['text_secondary'],
                 anchor='w', padx=16, pady=8).pack(fill='x')

    def select_all(self):
        for v in self.check_vars.values():
            v.set(True)

    def deselect_all(self):
        for v in self.check_vars.values():
            v.set(False)

    def set_ui_state(self, scanning=False, cleaning=False):
        self.is_scanning = scanning
        self.is_cleaning = cleaning
        busy = scanning or cleaning
        self.scan_btn['state'] = 'disabled' if busy else 'normal'
        self.clean_btn['state'] = 'disabled' if (busy or not self.scan_results) else 'normal'

        # 禁用/启用复选框
        for cat_id in self.cat_labels:
            frame = self.cat_labels[cat_id]['frame']
            for child in frame.winfo_children():
                if isinstance(child, tk.Checkbutton):
                    child.configure(state='disabled' if busy else 'normal')

        if scanning:
            self.progress.pack(fill='x', padx=16, pady=(4, 0))
            self.progress.start(15)
        else:
            self.progress.stop()
            self.progress.pack_forget()

    def start_scan(self):
        if self.is_scanning:
            return
        self.scan_results = None
        for cat_id in self.cat_labels:
            self.cat_labels[cat_id]['count']['text'] = '-'
            self.cat_labels[cat_id]['size']['text'] = ''
            self.cat_labels[cat_id]['status']['text'] = ''
        self.total_count_label['text'] = '扫描中...'
        self.total_size_label['text'] = ''
        self.status_var.set('\U0001f50d 正在扫描，请稍候...')
        self.set_ui_state(scanning=True)
        threading.Thread(target=self._do_scan, daemon=True).start()

    def _do_scan(self):
        try:
            selected = [k for k, v in self.check_vars.items() if v.get()]
            def prog_cb(cur, total, name):
                self.root.after(0, lambda: self.status_var.set(
                    f'\U0001f50d 正在扫描: {name} ({cur+1}/{total})'))
            results = scan_all(selected, progress_callback=prog_cb)
            self.scan_results = results
            self.root.after(0, self._update_scan_results)
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f'❌ 扫描出错: {e}'))
            self.root.after(0, lambda: self.set_ui_state(scanning=False))

    def _update_scan_results(self):
        if not self.scan_results:
            self.set_ui_state(scanning=False)
            self.status_var.set('扫描未获取到数据')
            return
        total_files = 0
        total_size = 0
        for cat_id, data in self.scan_results.items():
            cnt = data.get('count', 0)
            sz = data.get('size', 0)
            total_files += cnt
            total_size += sz
            lbl = self.cat_labels.get(cat_id)
            if lbl:
                lbl['count']['text'] = str(cnt)
                lbl['size']['text'] = format_size(sz) if sz > 0 else '无'
                lbl['size']['fg'] = COLORS['danger'] if sz > 0 else COLORS['text_secondary']
                lbl['status']['text'] = '\U0001f4c1' if cnt > 0 else '✅'
        self.total_count_label['text'] = f'总计: {total_files} 个文件'
        if total_size > 0:
            self.total_size_label['text'] = format_size(total_size)
            self.total_size_label['fg'] = COLORS['danger']
        else:
            self.total_size_label['text'] = '无垃圾文件'
            self.total_size_label['fg'] = COLORS['success']
        self.set_ui_state(scanning=False)
        self.clean_btn['state'] = 'normal' if total_files > 0 else 'disabled'
        if total_files > 0:
            self.status_var.set(f'✅ 扫描完成！发现 {total_files} 个垃圾文件，共 {format_size(total_size)}')
        else:
            self.status_var.set('✅ 扫描完成！未发现需要清理的垃圾文件')

    def start_clean(self):
        if self.is_cleaning or not self.scan_results:
            return
        selected = [k for k, v in self.check_vars.items() if v.get()]
        sel_data = {k: v for k, v in self.scan_results.items() if k in selected}
        total_sz = sum(d.get('size', 0) for d in sel_data.values())
        total_cnt = sum(d.get('count', 0) for d in sel_data.values())
        if total_cnt == 0:
            self.status_var.set('选中的分类中没有可清理的文件')
            return
        if not messagebox.askyesno('确认清理',
                                   f'确定要清理选中的 {total_cnt} 个文件吗？\n预计释放空间: {format_size(total_sz)}',
                                   icon='warning'):
            return
        self.set_ui_state(cleaning=True)
        self.status_var.set('\U0001f5d1️ 正在清理...')
        self.total_count_label['text'] = '清理中...'
        threading.Thread(target=self._do_clean, args=(sel_data,), daemon=True).start()

    def _do_clean(self, sel_data):
        try:
            def cat_cb(cur, total, name):
                self.root.after(0, lambda: self.status_var.set(
                    f'\U0001f5d1️ 正在清理: {name} ({cur+1}/{total})'))
            def file_cb(cur, total, fname):
                if total > 0:
                    pct = int((cur / total) * 100)
                    self.root.after(0, lambda: self.status_var.set(
                        f'\U0001f5d1️ 正在删除: {fname[:40]}... ({pct}%)'))
            results = clean_all(sel_data, progress_callback=cat_cb, file_callback=file_cb)
            ok = sum(r.get('success_count', 0) for r in results.values())
            fail = sum(r.get('fail_count', 0) for r in results.values())
            freed = sum(r.get('total_freed', 0) for r in results.values())
            self.root.after(0, lambda: self._update_clean_results(results, ok, fail, freed))
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f'❌ 清理出错: {e}'))
            self.root.after(0, lambda: self.set_ui_state(cleaning=False))

    def _update_clean_results(self, results, ok, fail, freed):
        for cat_id, result in results.items():
            lbl = self.cat_labels.get(cat_id)
            if not lbl:
                continue
            s = result.get('success_count', 0)
            f = result.get('fail_count', 0)
            lbl['status']['text'] = f'✅ {s}/{s+f}' if f > 0 else ('✅ 已清理' if s > 0 else '-')
        self.scan_results = None
        self.set_ui_state(cleaning=False)
        if fail > 0:
            self.status_var.set(f'⚠️ 清理完成！成功 {ok} 个，失败 {fail} 个，释放 {format_size(freed)}')
        else:
            self.status_var.set(f'✅ 清理完成！共清理 {ok} 个文件，释放 {format_size(freed)}')
        self.total_count_label['text'] = f'已清理 {ok} 个文件'
        self.total_size_label['text'] = f'-{format_size(freed)}'
        self.total_size_label['fg'] = COLORS['success']
        self.clean_btn['state'] = 'disabled'
        if fail > 0:
            errs = []
            for cid, r in results.items():
                for e in r.get('errors', []):
                    errs.append(f'[{cid}] {e}')
            if errs:
                messagebox.showwarning('清理详情', f'成功: {ok}\n失败: {fail}\n\n失败原因:\n' + '\n'.join(errs[:20]))

    def on_close(self):
        if self.is_scanning or self.is_cleaning:
            if not messagebox.askyesno('确认退出', '有任务正在执行，确定要退出吗？'):
                return
        self.root.destroy()

    def run(self):
        self.root.mainloop()
