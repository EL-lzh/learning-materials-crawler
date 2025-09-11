import datetime
import re
from urllib.parse import urljoin

from .base_crawler import BaseCrawler


class NanfangDailyCrawler(BaseCrawler):
    SOURCE_NAME = '南方日报'

    def _get_entry_urls(self) -> list[str]:
        return self.source_cfg.get('entry', []) or []

    @staticmethod
    def _extract_date_text(text: str) -> str:
        # 支持 2025-09-09 或 2025年09月09日
        m = re.search(r'(20\d{2})[年\-/.](\d{1,2})[月\-/.](\d{1,2})日?', text)
        if not m:
            return ''
        y, mth, d = m.group(1), int(m.group(2)), int(m.group(3))
        return f"{y}{mth:02d}{d:02d}"

    def _parse_list(self, html: str, base_url: str) -> list[str]:
        bs = self.soup(html)
        links = []
        for a in bs.select('a'):
            href = a.get('href')
            if not href:
                continue
            # 过滤站内新闻链接（经验规则，可按需收紧）
            if href.startswith('http') and 'southcn.com' not in href:
                continue
            full = urljoin(base_url, href)
            links.append(full)
        links = list(dict.fromkeys(links))
        if self.verbose:
            print(f'[PARSE] 南方日报 列表链接 {len(links)} 条')
        return links

    def _parse_article(self, html: str) -> tuple[str, str, str, str, str]:
        bs = self.soup(html)
        title = ''
        h1 = bs.find('h1')
        if h1 and h1.get_text(strip=True):
            title = h1.get_text(strip=True)
        elif bs.title:
            title = bs.title.get_text(strip=True)

        # 常见正文容器回退
        content_nodes = bs.select('article p, .article p, .content p, .news-cont p, .content-article p')
        content = '\n'.join(p.get_text(strip=True) for p in content_nodes if p.get_text(strip=True))

        meta_text = bs.get_text(' ', strip=True)
        date_found = self._extract_date_text(meta_text)
        author = ''
        column = ''
        return title, content, author, column, date_found

    def crawl(self, date_yyyymmdd: str):
        dest_dir = self.file_manager.ensure_dir(date_yyyymmdd, self.SOURCE_NAME)
        entry_urls = self._get_entry_urls()
        if self.verbose:
            print(f'[START] 南方日报 {date_yyyymmdd} 入口 {len(entry_urls)} 条')

        for entry in entry_urls:
            try:
                html = self.fetch(entry)
            except Exception:
                if self.verbose:
                    print(f'[SKIP] 列表失败 {entry}')
                continue

            list_urls = self._parse_list(html, entry)
            for url in list_urls:
                try:
                    art_html = self.fetch(url)
                except Exception:
                    continue

                title, content, author, column, found_date = self._parse_article(art_html)
                if found_date and found_date != date_yyyymmdd:
                    continue

                category = 'ALL(no_filter)'
                if not self.cfg.get('no_filter'):
                    ok, category = self.text_processor.classify(title, content)
                    if not ok:
                        if self.verbose:
                            print(f'[FILTER] 排除：{title[:30]}')
                        continue

                doc = self.formatter.format_document({
                    'source': self.SOURCE_NAME,
                    'date': date_yyyymmdd,
                    'author': author,
                    'column': column,
                    'url': url,
                }, title, self.text_processor.highlight_important(content))
                ext = (self.cfg.get('output_format') or 'txt').lower()
                fname = self.file_manager.build_filename(self.SOURCE_NAME, date_yyyymmdd, title, ext=ext)
                saved = self.file_manager.save_article(dest_dir, fname, doc, fmt=ext)
                if self.verbose:
                    print(f'[SAVE][{category}] {saved}')


