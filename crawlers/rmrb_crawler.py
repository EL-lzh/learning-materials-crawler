import datetime
from urllib.parse import urljoin

from .base_crawler import BaseCrawler


class PeopleDailyCrawler(BaseCrawler):
    def _build_layout_urls(self, date: datetime.date) -> list[str]:
        y = date.strftime('%Y')
        m = date.strftime('%m')
        d = date.strftime('%d')
        urls = []
        for pat in self.source_cfg.get('list_patterns', []):
            u = urljoin(self.source_cfg.get('base', ''), pat.format(YYYY=y, MM=m, DD=d))
            urls.append(u)
        return urls

    def _parse_page_list(self, html: str, base_url: str) -> list[str]:
        bs = self.soup(html)
        links = []
        page_list = bs.select('#pageList .right_title-name a')
        if not page_list:
            page_list = bs.select('.swiper-container .swiper-slide a')
        for a in page_list:
            href = a.get('href')
            if href:
                links.append(urljoin(base_url, href))
        if getattr(self, 'verbose', False):
            print(f'[PARSE] 版面链接 {len(links)} 条')
        return links

    def _parse_title_list(self, html: str, base_url: str) -> list[str]:
        bs = self.soup(html)
        links = []
        items = bs.select('#titleList li a')
        if not items:
            items = bs.select('ul.news-list li a')
        for a in items:
            href = a.get('href')
            if href and ('content' in href or 'nw.D110000renmrb' in href):
                links.append(urljoin(base_url, href))
        if getattr(self, 'verbose', False):
            print(f'[PARSE] 文章链接 {len(links)} 条')
        return links

    def _parse_article(self, html: str) -> tuple[str, str, str, str]:
        bs = self.soup(html)
        h1 = bs.find('h1').text.strip() if bs.find('h1') else ''
        h2 = bs.find('h2').text.strip() if bs.find('h2') else ''
        h3 = bs.find('h3').text.strip() if bs.find('h3') else ''
        title = ' '.join([t for t in [h3, h1, h2] if t])
        ps = bs.select('#ozoom p')
        content = '\n'.join(p.get_text(strip=True) for p in ps)
        author = ''
        column = ''
        return title, content, author, column

    def crawl(self, date_yyyymmdd: str):
        date = datetime.datetime.strptime(date_yyyymmdd, '%Y%m%d').date()
        dest_dir = self.file_manager.ensure_dir(date_yyyymmdd, '人民日报')

        layout_urls = self._build_layout_urls(date)
        if getattr(self, 'verbose', False):
            print(f'[START] 人民日报 {date_yyyymmdd} 布局URL {len(layout_urls)} 条')
        for layout_url in layout_urls:
            try:
                layout_html = self.fetch(layout_url)
            except Exception:
                if getattr(self, 'verbose', False):
                    print(f'[SKIP] 布局访问失败 {layout_url}')
                continue

            page_urls = self._parse_page_list(layout_html, layout_url)
            for page_url in page_urls:
                try:
                    page_html = self.fetch(page_url)
                except Exception:
                    continue

                article_urls = self._parse_title_list(page_html, page_url)
                for aurl in article_urls:
                    try:
                        art_html = self.fetch(aurl)
                        title, content, author, column = self._parse_article(art_html)

                        # 基于清单规则分类过滤
                        text_all = f"{title}\n{content}"
                        category = 'ALL(no_filter)'
                        if not self.cfg.get('no_filter'):
                            ok, category = self.text_processor.classify(title, content)
                            if not ok:
                                if getattr(self, 'verbose', False):
                                    print(f'[FILTER] 排除：{title[:30]}')
                                continue

                        content_marked = self.text_processor.highlight_important(content)
                        meta = {
                            'source': '人民日报',
                            'date': date_yyyymmdd,
                            'author': author,
                            'column': column,
                            'url': aurl,
                        }
                        doc = self.formatter.format_document(meta, title, content_marked)
                        fname = self.file_manager.build_filename('人民日报', date_yyyymmdd, title)
                        saved = self.file_manager.save_article(dest_dir, fname, doc)
                        if getattr(self, 'verbose', False):
                            print(f'[SAVE][{category}] {saved}')
                    except Exception:
                        if getattr(self, 'verbose', False):
                            print(f'[SKIP] 文章失败 {aurl}')
                        continue


