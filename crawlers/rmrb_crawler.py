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

    def _parse_article(self, html: str) -> tuple[str, str, str, str, str]:
        bs = self.soup(html)
        # 标题：过滤用取最长，展示用优先 h1
        h1 = bs.find('h1').get_text(strip=True) if bs.find('h1') else ''
        h2 = bs.find('h2').get_text(strip=True) if bs.find('h2') else ''
        h3 = bs.find('h3').get_text(strip=True) if bs.find('h3') else ''
        og = ''
        mt = bs.find('meta', attrs={'property': 'og:title'})
        if mt and mt.get('content'):
            og = mt.get('content').strip()
        doc_title = bs.title.get_text(strip=True) if bs.title else ''
        candidates = [t for t in [h1, h2, h3, og, doc_title] if t]
        filter_title = max(candidates, key=len) if candidates else (h1 or '')
        if h1 and h2:
            display_title = f"{h1}\n{h2}"
        else:
            display_title = h1 or filter_title
        if getattr(self, 'verbose', False):
            lengths = ', '.join([str(len(c)) for c in candidates]) if candidates else '0'
            print(f'[PARSE] 标题候选数={len(candidates)} 长度序列=[{lengths}] 过滤用=({filter_title}) 显示用=({display_title})')

        # 作者：p.sec 文本去掉 span（出版/时间）
        author = ''
        sec = bs.select_one('p.sec')
        if sec:
            author = sec.get_text(' ', strip=True)
            span = sec.find('span')
            if span:
                span_text = span.get_text(' ', strip=True)
                if span_text:
                    author = author.replace(span_text, '').strip()

        # 正文：保留 strong 为黑体标记
        content_lines = []
        for p in bs.select('#ozoom p'):
            segs = []
            # 只遍历 p 的直接子节点，避免 strong 文本重复（既在 strong 又在 descendants 文本）
            for child in p.contents:
                name = getattr(child, 'name', None)
                if name == 'strong':
                    text = child.get_text(strip=True)
                    if text:
                        segs.append('[[STRONG]]' + text + '[[/STRONG]]')
                elif name is None:
                    text = str(child).strip()
                    if text:
                        segs.append(text)
                else:
                    # 其他内联标签的纯文本
                    if hasattr(child, 'get_text'):
                        t = child.get_text(strip=True)
                        if t:
                            segs.append(t)
            line = ''.join(segs).strip()
            if line:
                content_lines.append(line)
        content = '\n'.join(content_lines)

        column = ''
        return filter_title, display_title, content, author, column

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
                        filter_title, display_title, content, author, column = self._parse_article(art_html)

                        # 去除正文中的重复标题/来源行，并提取简介
                        import re as _re
                        lines = [l.strip() for l in content.split('\n')]
                        clean_lines = []
                        date_pat = _re.compile(r'^《.+?》（\d{4}年\d{2}月\d{2}日）$')
                        for ln in lines:
                            if not ln:
                                continue
                            if ln == display_title:
                                continue
                            if ln.startswith('来源：') or ln.startswith('链接：'):
                                continue
                            if date_pat.match(ln):
                                continue
                            clean_lines.append(ln)
                        content = '\n'.join(clean_lines)

                        a2, intro, content_clean = self.text_processor.extract_author_and_intro(content)
                        if not author and a2:
                            author = a2
                        content = content_clean

                        # 基于清单规则分类过滤（用 filter_title）
                        text_all = f"{filter_title}\n{content}"
                        category = 'ALL(no_filter)'
                        if not self.cfg.get('no_filter'):
                            ok, category = self.text_processor.classify(filter_title, content)
                            if not ok:
                                if getattr(self, 'verbose', False):
                                    print(f'[FILTER] 排除：({filter_title})')
                                continue

                        content_marked = self.text_processor.highlight_important(content)
                        meta = {
                            'source': '人民日报',
                            'date': date_yyyymmdd,
                            'author': author,
                            'intro': intro,
                            'column': column,
                            'url': aurl,
                        }
                        doc = self.formatter.format_document(meta, display_title, content_marked)
                        ext = (self.cfg.get('output_format') or 'txt').lower()
                        fname = self.file_manager.build_filename('人民日报', date_yyyymmdd, filter_title, ext=ext)
                        saved = self.file_manager.save_article(dest_dir, fname, doc, fmt=ext)
                        if getattr(self, 'verbose', False):
                            print(f'[SAVE][{category}] {saved}')
                    except Exception:
                        if getattr(self, 'verbose', False):
                            print(f'[SKIP] 文章失败 {aurl}')
                        continue


