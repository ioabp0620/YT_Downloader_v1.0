import customtkinter as ctk
from ui.youtube_view import YouTubeView
import datetime
import subprocess
import os

class MainApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("多功能工具箱 Pro (Modular Edition) V1.1")
        self.geometry("1000x800")
        self.minsize(950, 750) 
        
        # 讓 Tabview 填滿主視窗 (row=0)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # 建立分頁系統 (支援未來擴充更多工具)
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 0))
        
        # 建立第一個應用程式分頁
        tab_youtube_name = "YouTube 下載"
        self.tab_youtube = self.tabview.add(tab_youtube_name)
        self.tabview.set(tab_youtube_name)
        
        # 將 YouTubeView (原先的 App) 掛載到這個分頁中，它會完美適應容器大小
        self.youtube_app = YouTubeView(self.tab_youtube, fg_color="transparent")
        self.youtube_app.pack(fill="both", expand=True)
        
        # 建立右下角的浮水印標籤
        self.footer_label = ctk.CTkLabel(self, text="", font=("Consolas", 11, "bold"), text_color="gray40")
        self.footer_label.grid(row=1, column=0, sticky="se", padx=15, pady=5)
        
        # 啟動時鐘循環
        self.update_time()

    def update_time(self):
        """每秒更新右下角時間"""
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.footer_label.configure(text=f"✨ AI 輔助開發 | 系統時間: {now_str}")
        self.after(1000, self.update_time) # 1000 毫秒後循環呼叫

if __name__ == "__main__":
    app = MainApp()
    app.mainloop()