import customtkinter as ctk
from tkinter import filedialog
import threading
import requests
from io import BytesIO
from PIL import Image
import re
import webbrowser
from downloader.youtube_module import YouTubeDownloader

class YouTubeView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        # 設定整體 Frame 佈局
        self.grid_columnconfigure(0, weight=1) # 控制區佔比 1
        self.grid_columnconfigure(1, weight=2) # 清單區佔比 2
        self.grid_rowconfigure(0, weight=1)
        
        self.yt_engine = YouTubeDownloader()
        self.save_path = "./downloads" 
        self.path_selected = False 
        self.playlist_data = [] # 儲存影片資訊 (dict)
        self.checkboxes = []    # 儲存勾選框物件

        # --- UI 配置 ---
        # --- 左側控制區 ---
        self.left_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.left_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)

        self.label = ctk.CTkLabel(self.left_frame, text="YouTube Downloader V1.1", font=("Inter", 24, "bold"))
        self.label.pack(pady=20)

        self.url_entry = ctk.CTkEntry(self.left_frame, placeholder_text="貼上 YouTube 連結...", width=400)
        self.url_entry.pack(pady=5)
        
        self.preview_btn = ctk.CTkButton(self.left_frame, text="解析影片資訊", command=self.start_preview_thread)
        self.preview_btn.pack(pady=5)
        
        # 新增：解析專用進度條 (初始隱藏)
        self.parse_progress = ctk.CTkProgressBar(self.left_frame, width=400, mode="indeterminate")

        self.cover_label = ctk.CTkLabel(self.left_frame, text="等待解析...", width=320, height=180, fg_color="gray20", corner_radius=10)
        self.cover_label.pack(pady=10)

        self.path_frame = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        self.path_frame.pack(pady=10)
        self.path_label = ctk.CTkLabel(self.path_frame, text=f"儲存至: {self.save_path}", font=("Inter", 11))
        self.path_label.pack(side="left", padx=10)
        self.path_btn = ctk.CTkButton(self.path_frame, text="更改路徑", width=80, command=self.choose_path)
        self.path_btn.pack(side="left")

        self.format_menu = ctk.CTkOptionMenu(self.left_frame, values=["MP4", "WebM", "MP3", "WAV"])
        self.format_menu.pack(pady=10)

        self.download_btn = ctk.CTkButton(self.left_frame, text="開始下載", fg_color="#1f538d", font=("Inter", 14, "bold"), command=self.start_download_thread)
        self.download_btn.pack(pady=10)

        # --- 解析資訊顯示區 ---
        self.video_title_label = ctk.CTkLabel(self.left_frame, text="", font=("Inter", 18, "bold"), wraplength=450, justify="center")
        self.video_title_label.pack(pady=(15, 0))
        
        self.video_info_label = ctk.CTkLabel(self.left_frame, text="", font=("Inter", 14), text_color="gray50")
        self.video_info_label.pack(pady=(5, 15))

        self.progress_label = ctk.CTkLabel(self.left_frame, text="準備就緒", font=("Inter", 13))
        self.progress_label.pack()
        
        self.progress_bar = ctk.CTkProgressBar(self.left_frame, width=400)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=10)

        self.stats_label = ctk.CTkLabel(self.left_frame, text="速度: -- | 剩餘: -- | 大小: --", font=("Consolas", 11), text_color="gray")
        self.stats_label.pack(pady=5)

        # --- 右側清單區 ---
        self.sidebar = ctk.CTkScrollableFrame(self, label_text="下載清單 (勾選欲下載項目)")
        self.sidebar.grid(row=0, column=1, sticky="nsew", padx=(0, 20), pady=20)
        
        self.sidebar_tools = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.sidebar_tools.pack(fill="x", padx=5, pady=5)
        
        self.all_btn = ctk.CTkButton(self.sidebar_tools, text="全選", width=60, height=22, font=("Inter", 10), command=lambda: self.toggle_all(True))
        self.all_btn.pack(side="left", padx=2)
        self.none_btn = ctk.CTkButton(self.sidebar_tools, text="全不選", width=60, height=22, font=("Inter", 10), command=lambda: self.toggle_all(False))
        self.none_btn.pack(side="left", padx=2)

        self.empty_sidebar_label = ctk.CTkLabel(self.sidebar, text="暫無清單資料", text_color="gray")
        self.empty_sidebar_label.pack(pady=20)

    def format_size(self, b):
        if not b: return "--"
        for unit in ['B', 'KB', 'MB', 'GB']:
            if b < 1024:
                return f"{b:.1f} {unit}"
            b /= 1024
        return f"{b:.1f} TB"

    def format_duration(self, seconds):
        if not seconds: return "--:--"
        hours = seconds // 3600
        mins = (seconds % 3600) // 60
        secs = seconds % 60
        if hours > 0:
            return f"{int(hours):02d}:{int(mins):02d}:{int(secs):02d}"
        return f"{int(mins):02d}:{int(secs):02d}"

    def update_sidebar(self, entries):
        for wg in self.sidebar.winfo_children():
            if wg not in (self.sidebar_tools, self.empty_sidebar_label):
                wg.destroy()
        
        self.empty_sidebar_label.pack_forget()
        self.checkboxes = []
        self.status_labels = []
        self.playlist_data = entries
        
        if not entries:
            self.empty_sidebar_label.pack(pady=20)
            return

        header_frame = ctk.CTkFrame(self.sidebar, fg_color="gray25", corner_radius=5)
        header_frame.pack(fill="x", padx=5, pady=(5, 5))
        
        ctk.CTkLabel(header_frame, text="大小", font=("Inter", 12, "bold"), width=80, anchor="center").pack(side="right", padx=5)
        ctk.CTkLabel(header_frame, text="時長", font=("Inter", 12, "bold"), width=70, anchor="center").pack(side="right", padx=5)
        ctk.CTkLabel(header_frame, text="已選", font=("Inter", 12, "bold"), width=35).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="影片標題 (連結跳轉)", font=("Inter", 12, "bold"), anchor="w").pack(side="left", padx=5, fill="x", expand=True)

        for i, entry in enumerate(entries):
            item_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
            item_frame.pack(fill="x", padx=5, pady=2)
            
            raw_size = entry.get('filesize')
            size_str = self.format_size(raw_size) if raw_size else "--"
            size_lbl = ctk.CTkLabel(item_frame, text=size_str, font=("Consolas", 12), text_color="gray60", width=80, anchor="center")
            size_lbl.pack(side="right", padx=5)
            
            raw_duration = entry.get('duration')
            duration_str = self.format_duration(raw_duration) if raw_duration else "--:--"
            dur_lbl = ctk.CTkLabel(item_frame, text=duration_str, font=("Consolas", 12, "bold"), text_color="gray70", width=70, anchor="center")
            dur_lbl.pack(side="right", padx=5)
            
            cb = ctk.CTkCheckBox(item_frame, text="", width=24)
            cb.select()
            cb.pack(side="left", padx=5)
            self.checkboxes.append(cb)
            
            status_lbl = ctk.CTkLabel(item_frame, text="", font=("Inter", 12, "bold"), text_color="#10b981", width=1)
            status_lbl.pack(side="left", padx=(0, 5))
            self.status_labels.append(status_lbl)
            
            title = entry['title']
            display_title = f"{i+1}. {title[:28]}..." if len(title) > 28 else f"{i+1}. {title}"
            link_lbl = ctk.CTkLabel(item_frame, text=display_title, font=("Inter", 14), text_color=("#1f538d", "#5da1ff"), cursor="hand2", anchor="w")
            link_lbl.pack(side="left", padx=(0, 5), fill="x", expand=True)
            link_lbl.bind("<Button-1>", lambda e, url=entry['url']: webbrowser.open(url))

    def toggle_all(self, state):
        for cb in self.checkboxes:
            if state: cb.select()
            else: cb.deselect()

    def highlight_sidebar(self, index):
        for i, cb in enumerate(self.checkboxes):
            frame = cb.master
            if i == (index - 1):
                frame.configure(fg_color="gray25")
            else:
                frame.configure(fg_color="transparent")

    def mark_as_downloaded(self, index):
        try:
            lbl = self.status_labels[index - 1]
            lbl.configure(text="✅")
            self.checkboxes[index - 1].deselect()
        except:
            pass

    def choose_path(self):
        path = filedialog.askdirectory()
        if path:
            self.save_path = path
            self.path_label.configure(text=f"儲存至: {self.save_path}")
            self.path_selected = True

    def start_preview_thread(self):
        url = self.url_entry.get()
        if not url: return
        self.preview_btn.configure(state="disabled", text="解析中...")
        self.video_title_label.configure(text="") 
        self.video_info_label.configure(text="")
        
        self.parse_progress.pack(after=self.preview_btn, pady=5)
        self.parse_progress.start()
        threading.Thread(target=self.load_preview, args=(url,), daemon=True).start()

    def load_preview(self, url):
        try:
            info = self.yt_engine.get_info(url)
            is_playlist_url = 'list=' in url
            is_playlist_obj = info.get('_type') == 'playlist'
            title = info.get('title', '未知')
            
            if is_playlist_obj:
                entries = info.get('entries', [])
                count = len(list(entries)) if entries else 0
                title_text = f"播放清單: {title}"
                info_text = f"共 {count} 部影片 | 播放清單模式"
            elif is_playlist_url:
                filesize = info.get('filesize') or info.get('filesize_approx')
                size_str = self.format_size(filesize)
                title_text = title
                info_text = f"預估大小: {size_str} | 已偵測到背景播放清單"
            else:
                filesize = info.get('filesize') or info.get('filesize_approx')
                size_str = self.format_size(filesize)
                title_text = title
                info_text = f"預估大小: {size_str} | 單一影片模式"

            img_url = info.get('thumbnail')
            import requests
            response = requests.get(img_url, timeout=10)
            img_data = Image.open(BytesIO(response.content))
            ctk_img = ctk.CTkImage(light_image=img_data, dark_image=img_data, size=(320, 180))
            
            self.after(0, lambda: self.cover_label.configure(image=ctk_img, text=""))
            self.after(0, lambda: self.video_title_label.configure(text=title_text))
            self.after(0, lambda: self.video_info_label.configure(text=info_text))
            self.after(0, lambda: self.progress_label.configure(text="✅ 解析成功"))
            
            if is_playlist_url:
                threading.Thread(target=self.fetch_playlist_sidebar, args=(url,), daemon=True).start()
            else:
                self.after(0, lambda: self.update_sidebar([])) 

        except Exception as e:
            self.after(0, lambda: self.progress_label.configure(text="❌ 解析失敗，請檢查網址"))
        finally:
            self.after(0, self.stop_parse_ui)

    def stop_parse_ui(self):
        self.preview_btn.configure(state="normal", text="解析影片資訊")
        self.parse_progress.stop()
        self.parse_progress.pack_forget()

    def fetch_playlist_sidebar(self, url):
        try:
            entries = self.yt_engine.get_playlist_titles(url)
            self.after(0, lambda: self.update_sidebar(entries))
        except:
            pass

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                p_str = d.get('_percent_str', '0%')
                p_clean = re.sub(r'\x1b\[[0-9;]*m', '', p_str).strip().replace('%', '')
                progress_val = float(p_clean) / 100
                speed = d.get('_speed_str', 'N/A')
                eta = d.get('_eta_str', 'N/A')
                downloaded = d.get('downloaded_bytes', 0)
                total = d.get('total_bytes') or d.get('total_bytes_estimate')
                size_info = f"{self.format_size(downloaded)} / {self.format_size(total)}"
                
                p_idx = d.get('playlist_index')
                p_total = d.get('n_entries')
                playlist_info = f"{p_idx}/{p_total}" if p_idx and p_total else ""

                self.after(0, self.update_progress_ui, progress_val, p_clean, speed, eta, size_info, playlist_info)
            except:
                pass
        
        elif d['status'] == 'finished':
            self.after(0, lambda: self.progress_bar.set(1))
            self.after(0, lambda: self.progress_label.configure(text="✅ 下載完成！正在合併影音或轉檔..."))
            self.after(0, lambda: self.stats_label.configure(text="處理中，請稍候..."))
            
            p_idx = d.get('info_dict', {}).get('playlist_index') or d.get('playlist_index')
            if p_idx:
                real_idx = getattr(self, 'download_mapping', {}).get(p_idx, p_idx)
                self.after(0, lambda idx=real_idx: self.mark_as_downloaded(idx))
            elif getattr(self, 'checkboxes', None) and len(self.checkboxes) == 1:
                self.after(0, lambda: self.mark_as_downloaded(1))

    def update_progress_ui(self, val, percent, speed, eta, size_info, playlist_info=""):
        self.progress_bar.set(val)
        prefix = f"[{playlist_info}] " if playlist_info else ""
        self.progress_label.configure(text=f"{prefix}下載中... {percent}% ({size_info})")
        self.stats_label.configure(text=f"速度: {speed} | 剩餘時間: {eta}")
        
        if "/" in playlist_info:
            try:
                raw_idx = int(playlist_info.split("/")[0])
                real_idx = getattr(self, 'download_mapping', {}).get(raw_idx, raw_idx)
                self.highlight_sidebar(real_idx)
            except:
                pass

    def start_download_thread(self):
        url = self.url_entry.get()
        fmt = self.format_menu.get()
        if not url: return
        
        selected_urls = []
        self.download_mapping = {}
        if getattr(self, 'checkboxes', None):
            dl_index = 1
            for i, cb in enumerate(self.checkboxes):
                if cb.get():
                    selected_urls.append(self.playlist_data[i]['url'])
                    self.download_mapping[dl_index] = i + 1 
                    dl_index += 1
            if not selected_urls:
                self.progress_label.configure(text="⚠️ 請至少勾選一個項目")
                return
        else:
            selected_urls = [url]
            self.download_mapping = {1: 1}

        if not self.path_selected:
            self.choose_path()
            if not self.path_selected: 
                return

        self.download_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.stats_label.configure(text="正在啟動下載...")
        
        threading.Thread(target=self.run_download, args=(selected_urls, fmt), daemon=True).start()

    def run_download(self, urls, fmt):
        try:
            self.yt_engine.download(urls, fmt, self.save_path, self.progress_hook)
            self.after(0, lambda: self.progress_label.configure(text="✨ 下載成功！已存至資料夾"))
            self.after(0, lambda: self.stats_label.configure(text="任務結束"))
        except Exception as e:
            error_msg = str(e)[:50]
            self.after(0, lambda: self.progress_label.configure(text=f"❌ 錯誤: {error_msg}"))
        finally:
            self.after(0, lambda: self.download_btn.configure(state="normal"))
