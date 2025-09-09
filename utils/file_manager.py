import os
import re
import shutil
from typing import Optional


class FileManager:
    def __init__(self, output_dir: str):
        self.output_dir = os.path.abspath(output_dir)

    def ensure_dir(self, date_yyyymmdd: str, source: str) -> str:
        date_dir = os.path.join(self.output_dir, date_yyyymmdd)
        source_dir_name = f"{date_yyyymmdd}《{source}》"
        dest_dir = os.path.join(date_dir, source_dir_name)
        # 若已存在，则先删除以确保当次输出为最新
        if os.path.isdir(dest_dir):
            shutil.rmtree(dest_dir, ignore_errors=True)
        os.makedirs(dest_dir, exist_ok=True)
        return dest_dir

    @staticmethod
    def sanitize_title(title: str, max_len: int = 80) -> str:
        title = title.strip()
        if len(title) > max_len:
            title = title[:max_len].rstrip() + '…'
        title = re.sub(r'[\\/:*?"<>|]', ' ', title)
        return title

    def build_filename(self, source: str, date_yyyymmdd: str, title: str, max_title_len: int = 40) -> str:
        y, m, d = date_yyyymmdd[:4], date_yyyymmdd[4:6], date_yyyymmdd[6:8]
        date_hans = f"{y}年{m}月{d}日"
        title_clean = self.sanitize_title(title, max_len=max_title_len)
        return f"《{source}》（{date_hans}）{title_clean}.txt"

    def save_article(self, dest_dir: str, filename: str, content: str):
        path = os.path.join(dest_dir, filename)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return path


