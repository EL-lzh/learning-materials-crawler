from urllib.parse import urljoin

from .base_crawler import BaseCrawler


class QiushiCrawler(BaseCrawler):
    SOURCE_NAME = '求是'

    def _get_entry_urls(self) -> list[str]:
        return self.source_cfg.get('entry', []) or []

    def _parse_list(self, html: str, base_url: str) -> list[str]:
        bs = self.soup(html)
        links = []
        for a in bs.select('a'):
            href = a.get('href')
            if not href:
                continue
            full = urljoin(base_url, href)
            if 'qstheory.cn' not in full:
                continue
            links.append(full)
        links = list(dict.fromkeys(links))
        if self.verbose:
            print(f'[PARSE] 求是 列表链接 {len(links)} 条')
        return links

    def _parse_article(self, html: str) -> tuple[str, str, str, str]:
        bs = self.soup(html)
        title = ''
        h1 = bs.find('h1')
        if h1 and h1.get_text(strip=True):
            title = h1.get_text(strip=True)
        elif bs.title:
            title = bs.title.get_text(strip=True)
        content_nodes = bs.select('article p, .article p, .text p, .content p')
        content = '\n'.join(p.get_text(strip=True) for p in content_nodes if p.get_text(strip=True))
        author = ''
        column = ''
        return title, content, author, column

    def crawl(self, date_yyyymmdd: str):
        dest_dir = self.file_manager.ensure_dir(date_yyyymmdd, self.SOURCE_NAME)
        entry_urls = self._get_entry_urls()
        if self.verbose:
            print(f'[START] 求是 {date_yyyymmdd} 入口 {len(entry_urls)} 条')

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

                title, content, author, column = self._parse_article(art_html)

                # 求是：优先命中特定署名或“编辑部”“党组/党组书记”
                text = f"{title}\n{content}"
                must = any(k in text for k in ['编辑部', '党组', '党组书记']) or self.text_processor.matches_signature(text)
                if not must and not self.cfg.get('no_filter'):
                    if self.verbose:
                        print(f'[FILTER] 排除：{title[:30]}')
                    continue

                ok, category = self.text_processor.classify(title, content) if not self.cfg.get('no_filter') else (True, 'ALL(no_filter)')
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


