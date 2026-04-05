from abc import ABC, abstractmethod

class BaseDownloader(ABC):
    @abstractmethod
    def get_info(self, url):
        """獲取影片資訊（標題、封面、格式清單）"""
        pass

    @abstractmethod
    def download(self, url, format_id, output_path):
        """執行下載"""
        pass