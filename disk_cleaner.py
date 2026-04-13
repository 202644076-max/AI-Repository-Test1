import os
import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

class DiskCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("디스크 정리기 (Pro 디자인 버전)")
        self.root.geometry("850x650")
        self.root.configure(bg="#f8f9fa") # 전체 배경 화이트그레이
        
        self.current_folder = ""
        self.total_folder_size = 0 
        
        self.default_font = ("Malgun Gothic", 10)
        self.bold_font = ("Malgun Gothic", 10, "bold")
        
        self.setup_style()
        self.setup_ui()

    def setup_style(self):
        style = ttk.Style()
        # 깔끔하고 평면적인 모던 테마(clam) 적용
        if "clam" in style.theme_names():
            style.theme_use("clam")
            
        # 표(Treeview) 디자인 세부 조정
        style.configure("Treeview", 
                        font=self.default_font, 
                        rowheight=35, # 행 높이를 키워서 답답함 해소
                        background="#ffffff",
                        fieldbackground="#ffffff",
                        borderwidth=0)
        style.map("Treeview", background=[('selected', '#ebf8ff')], foreground=[('selected', '#2b6cb0')])
        
        # 표 헤더(열 제목) 디자인
        style.configure("Treeview.Heading", 
                        font=self.bold_font, 
                        background="#e2e8f0", 
                        foreground="#4a5568", 
                        borderwidth=1)
                        
        # 진행바 디자인
        style.configure("TProgressbar", thickness=15)

    def setup_ui(self):
        # 1. 상단 타이틀 및 컨트롤 배너
        top_frame = tk.Frame(self.root, bg="#ffffff", pady=15, padx=20)
        top_frame.pack(fill=tk.X, side=tk.TOP)
        
        # 하단 그림자/구분선 느낌의 얇은 프레임
        tk.Frame(self.root, bg="#e2e8f0", height=1).pack(fill=tk.X)
        
        btn_load = tk.Button(top_frame, text="📁 시작 폴더 선택", command=self.load_folder, 
                             bg="#3182ce", fg="white", font=self.bold_font, 
                             relief="flat", padx=15, pady=5, cursor="hand2")
        btn_load.pack(side=tk.LEFT)
        
        self.lbl_info = tk.Label(top_frame, text="현재 경로: 지정되지 않음", font=self.default_font, bg="#ffffff", fg="#718096")
        self.lbl_info.pack(side=tk.LEFT, padx=15)
        
        # 2. 메인 컨텐츠 영역 (표)
        mid_frame = tk.Frame(self.root, bg="#f8f9fa", padx=20, pady=20)
        mid_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ("check", "name", "days", "size")
        self.tree = ttk.Treeview(mid_frame, columns=columns, show="headings", selectmode="none")
        
        self.tree.heading("check", text="선택")
        self.tree.heading("name", text="파일 및 폴더 이름", command=lambda: self.sort_column("name", False))
        self.tree.heading("days", text="방치된 기간 (일)", command=lambda: self.sort_column("days", False))
        self.tree.heading("size", text="파일 크기 (MB)", command=lambda: self.sort_column("size", False))
        
        self.tree.column("check", width=50, anchor=tk.CENTER)
        self.tree.column("name", width=400, anchor=tk.W)
        self.tree.column("days", width=150, anchor=tk.CENTER)
        self.tree.column("size", width=150, anchor=tk.E)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(mid_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.config(yscrollcommand=scrollbar.set)
        
        self.tree.bind("<ButtonRelease-1>", self.on_click)
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # 3. 하단 요약 및 액션 바
        bottom_frame = tk.Frame(self.root, bg="#ffffff", pady=15, padx=20)
        bottom_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        tk.Frame(self.root, bg="#e2e8f0", height=1).pack(fill=tk.X, side=tk.BOTTOM)
        
        # 왼쪽 하단: 상태바(게이지) 및 텍스트
        status_frame = tk.Frame(bottom_frame, bg="#ffffff")
        status_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.lbl_visual = tk.Label(status_frame, text="✅ 확보 가능 공간: 0 MB / 전체 0 MB (0.0%)", 
                                   font=self.bold_font, bg="#ffffff", fg="#2d3748")
        self.lbl_visual.pack(side=tk.TOP, anchor=tk.W, pady=(0, 5))
        
        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(status_frame, variable=self.progress_var, maximum=100)
        self.progress.pack(side=tk.TOP, fill=tk.X, padx=(0, 20))
        
        # 오른쪽 하단: 삭제 버튼과 전체 선택 버튼
        btn_delete = tk.Button(bottom_frame, text="🗑️ 체크된 항목 지우기", command=self.delete_files, 
                               bg="#e53e3e", fg="white", font=self.bold_font, 
                               relief="flat", padx=20, pady=10, cursor="hand2")
        btn_delete.pack(side=tk.RIGHT)
        
        btn_select_all = tk.Button(bottom_frame, text="☑ 전체 선택/해제", command=self.toggle_select_all, 
                                   bg="#edf2f7", fg="#2d3748", font=self.bold_font, 
                                   relief="flat", padx=15, pady=10, cursor="hand2")
        btn_select_all.pack(side=tk.RIGHT, padx=10)

    def load_folder(self):
        folder = filedialog.askdirectory(title="정리할 폴더를 선택하세요")
        if not folder: 
            return
        self.current_folder = folder
        self.refresh_list()

    def refresh_list(self):
        self.lbl_info.config(text=f"현재 폴더: {self.current_folder}")
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        self.total_folder_size = 0
        now = datetime.datetime.now()
        
        dirs_list = []
        files_list = []
        
        parent_dir = os.path.dirname(self.current_folder)
        if self.current_folder != parent_dir:
            self.tree.insert("", tk.END, values=("", "🔙  [상위 폴더로 이동]", "-", "-"))
            
        try:
            allItems = os.listdir(self.current_folder)
        except PermissionError:
            messagebox.showerror("권한 오류", "이 폴더를 읽을 권한이 없습니다.")
            return

        for item in allItems:
            path = os.path.join(self.current_folder, item)
            
            if os.path.isdir(path):
                dirs_list.append(item)
            elif os.path.isfile(path):
                size_bytes = os.path.getsize(path)
                size_mb = round(size_bytes / (1024 * 1024), 2)
                self.total_folder_size += size_bytes
                
                mtime = os.path.getmtime(path)
                mdate = datetime.datetime.fromtimestamp(mtime)
                diff = now - mdate
                days_ago = diff.days
                
                files_list.append((item, days_ago, size_mb))
                
        for d in sorted(dirs_list):
            self.tree.insert("", tk.END, values=("", f"📁  {d}", "-", "-"))
            
        for f in sorted(files_list, key=lambda x: x[0]):
            self.tree.insert("", tk.END, values=("☐", f"📄  {f[0]}", f[1], f[2]))
                
        self.update_visualization() 
        
    def on_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region == "cell":
            column = self.tree.identify_column(event.x)
            if column == "#1":
                item = self.tree.identify_row(event.y)
                values = list(self.tree.item(item, "values"))
                
                if values[0] in ["☐", "☑"]:
                    values[0] = "☑" if values[0] == "☐" else "☐"
                    self.tree.item(item, values=values)
                    self.update_visualization()

    def on_double_click(self, event):
        item = self.tree.focus()
        if not item: return
        
        values = self.tree.item(item, "values")
        name = values[1]
        
        if name.startswith("🔙"):
            self.current_folder = os.path.dirname(self.current_folder)
            self.refresh_list()
            
        elif name.startswith("📁  "):
            real_folder_name = name.replace("📁  ", "")
            self.current_folder = os.path.join(self.current_folder, real_folder_name)
            self.refresh_list()

    def update_visualization(self):
        selected_size_mb = 0
        
        for item in self.tree.get_children():
            values = self.tree.item(item, 'values')
            if values[0] == "☑":
                try:
                    size_mb = float(values[3])
                    selected_size_mb += size_mb
                except ValueError: pass
            
        total_mb = round(self.total_folder_size / (1024 * 1024), 2)
        
        if total_mb > 0:
            percentage = (selected_size_mb / total_mb) * 100
            self.progress_var.set(percentage)
        else:
            percentage = 0
            self.progress_var.set(0)
            
        self.lbl_visual.config(text=f"✅ 확보 가능 공간: {round(selected_size_mb, 2)} MB / 전체 {total_mb} MB ({round(percentage, 1)}%)")

    def sort_column(self, col, reverse):
        # 1학년 학습용 기본 정렬 구현 (폴더도 함께 섞일 수 있습니다)
        l = [(self.tree.set(k, col), k) for k in self.tree.get_children('')]
        if col in ["days", "size"]:
            def numeric_sort(t):
                try: return float(t[0])
                except: return -1 # 폴더 등의 "-" 기호는 음수로 처리하여 위나 아래로 뺌
            l.sort(key=numeric_sort, reverse=reverse)
        else:
            l.sort(reverse=reverse)

        for index, (val, k) in enumerate(l):
            self.tree.move(k, '', index)

        self.tree.heading(col, command=lambda: self.sort_column(col, not reverse))

    def toggle_select_all(self):
        items = self.tree.get_children()
        
        # 파일 요소들만 추림 (폴더 및 상위이동 버튼은 체크박스가 없음)
        target_items = []
        for item in items:
            val = self.tree.item(item, "values")[0]
            if val in ["☐", "☑"]:
                target_items.append(item)
                
        if not target_items: return
            
        # 모든 파일이 이미 '☑'인지 확인
        all_checked = all(self.tree.item(item, "values")[0] == "☑" for item in target_items)
        
        # 모두 켜져있다면 모두 끄고, 하나라도 꺼져있다면 모두 켬!
        new_val = "☐" if all_checked else "☑"
        
        for item in target_items:
            values = list(self.tree.item(item, "values"))
            values[0] = new_val
            self.tree.item(item, values=values)
            
        self.update_visualization()

    def delete_files(self):
        checked_items = []
        for item in self.tree.get_children():
            values = self.tree.item(item, "values")
            if values[0] == "☑":
                filename = values[1].replace("📄  ", "") # 이름 앞의 아이콘 떼어내기
                checked_items.append(filename)
                
        if not checked_items:
            messagebox.showwarning("알림", "삭제할 파일을 1개 이상 체크해주세요.")
            return
            
        # 체크된 항목들에 대해 삭제 의사를 한 번 더 묻습니다 (치명적인 실수 방지용)
        confirm = messagebox.askyesno("삭제 경고", f"선택하신 {len(checked_items)}개의 파일을 완전히 삭제하시겠습니까?\n(휴지통으로 가지 않고 영구 삭제됩니다)")
        
        if confirm:
            success_count = 0
            fail_count = 0
            
            # 리스트에 모아둔 파일들을 순회하며 삭제 수행
            for filename in checked_items:
                target_path = os.path.join(self.current_folder, filename)
                try:
                    os.remove(target_path)  # 실제 파일 삭제 명령
                    success_count += 1
                except Exception as e:
                    fail_count += 1
            
            # 결과 알림 및 화면 새로고침
            result_msg = f"✅ {success_count}개의 파일이 영구 삭제되었습니다."
            if fail_count > 0:
                result_msg += f"\n❌ (권한/사용중 오류 등으로 {fail_count}개 삭제 실패)"
                
            messagebox.showinfo("삭제 처리 완료", result_msg)
            self.refresh_list()  # 표 새로고침 (삭제된 파일이 사라지게 됨)

if __name__ == "__main__":
    root = tk.Tk()
    app = DiskCleanerApp(root)
    root.mainloop()
