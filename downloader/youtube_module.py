import yt_dlp
import re

class YouTubeDownloader:
    def get_info(self, url):
        # 預覽階段優先採用 noplaylist 以加速，尤其是應對 Mix 播放清單的長網址
        ydl_opts = {'quiet': True, 'no_warnings': True, 'noplaylist': True}
        
        # 如果是純播放清單（只有 list= 沒有 watch?v=），則允許解析清單
        if 'list=' in url and 'watch?v=' not in url:
            ydl_opts['noplaylist'] = False
            ydl_opts['extract_flat'] = 'in_playlist' # 僅抓取清單結構不抓取每部影片完整資訊

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False)

    def get_playlist_titles(self, url):
        """抓取清單內的影片資訊 (含連結與預估大小)"""
        ydl_opts = {
            'quiet': True, 
            'no_warnings': True, 
            'extract_flat': True,
            'lazy_playlist': True,
            'playlist_items': '1-100', # 預覽上限
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if not info: return []
                
                entries = info.get('entries', [])
                results = []
                # 遍歷時增加容錯，避免單一影片解析失敗影響全體
                for i, entry in enumerate(entries):
                    if not entry: continue
                    try:
                        results.append({
                            'title': entry.get('title') or f"影片 {i+1}",
                            'url': entry.get('url') or entry.get('original_url'),
                            'filesize': entry.get('filesize') or entry.get('filesize_approx'),
                            'duration': entry.get('duration')
                        })
                    except:
                        continue
                return results
        except Exception as e:
            # 針對 "unviewable" 等錯誤靜默處理，返回空清單避免視窗卡死
            return []

    def download(self, urls, format_type, save_path, progress_callback):
        if isinstance(urls, str):
            urls = [urls]

        # 設定 ffmpeg 路徑 (支援 PyInstaller 打包與本機測試)
        import sys
        import os
        
        ffmpeg_location = None
        if getattr(sys, 'frozen', False):
            # PyInstaller 打包後的臨時目錄
            ffmpeg_dir = sys._MEIPASS
            if os.path.exists(os.path.join(ffmpeg_dir, 'ffmpeg.exe')):
                ffmpeg_location = ffmpeg_dir
        else:
            # 本地開發目錄 (目前這行會抓取這個 .py 所在的目錄上一層)
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
            if os.path.exists(os.path.join(base_dir, 'ffmpeg.exe')):
                ffmpeg_location = base_dir

        # 根據選擇設定格式
        ydl_opts = {
            'progress_hooks': [progress_callback],
            'outtmpl': f'{save_path}/%(title)s.%(ext)s',
            'quiet': True,
            'noprogress': True,
            'noplaylist': True, # 強制單一檔案模式，防止動態清單隨機變更導致偏移
        }
        
        if ffmpeg_location:
            ydl_opts['ffmpeg_location'] = ffmpeg_location

        
        if format_type in ['MP3', 'WAV']:
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': format_type.lower(),
                    'preferredquality': '192',
                }],
            })
        else:
            ydl_opts.update({
                'format': f'bestvideo[ext={format_type.lower()}]+bestaudio/best/best',
                'merge_output_format': format_type.lower(),
            })

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download(urls)