import re
from typing import Dict, List


class TextProcessor:
    def __init__(self, keywords_cfg: Dict):
        self.keywords_cfg = keywords_cfg or {}
        self.leaders = self.keywords_cfg.get('leaders', {})
        self.signatures = set(self.keywords_cfg.get('signatures', []))
        self.columns = self.keywords_cfg.get('columns', {})
        self.important_terms = set(self.keywords_cfg.get('important_terms', []))
        # 细分规则
        self.rules = self.keywords_cfg.get('rules', {})
        self.exclude_terms = set(self.keywords_cfg.get('exclude_terms', []))

    def matches_leader(self, text: str) -> bool:
        for leader, terms in self.leaders.items():
            if leader in text:
                return True
            for t in terms:
                if t in text:
                    return True
        return False

    def matches_signature(self, text: str) -> bool:
        return any(sig in text for sig in self.signatures)

    def highlight_important(self, text: str) -> str:
        # 简单加粗标记：使用 **词** 表示，后续可导出 Word 再渲染
        def repl(m):
            return f"**{m.group(0)}**"

        for term in sorted(self.important_terms, key=len, reverse=True):
            text = re.sub(re.escape(term), repl, text)
        return text

    @staticmethod
    def _contains_any(text: str, patterns: list[str]) -> bool:
        for p in patterns:
            if p and p in text:
                return True
        return False

    def _excluded(self, text: str) -> bool:
        return self._contains_any(text, list(self.exclude_terms))

    def classify(self, title: str, body: str) -> tuple[bool, str]:
        text = f"{title}\n{body}"

        # 先排除
        if self._excluded(text):
            return False, ''
        # 1) 习近平相关新闻（要求标题出现"习近平"）
        if '习近平' in title:
            return True, '习近平相关新闻'

        # 1.1) 习近平相关评论员文章（标题含评论员，且文中出现“习近平”或相关术语）
        if '评论员' in title and (('习近平' in text) or self._contains_any(text, sum(self.leaders.values(), []))):
            return True, '习近平相关新闻/评论员文章'

        # 2) 中共中央国务院重要文件（标题须含中共中央/国务院，且含印发/发布）
        if (('中共中央' in title) or ('国务院' in title)) and (('印发' in title) or ('发布' in title)):
            return True, '中共中央国务院重要文件'

        # 3) 理论版：学习贯彻新思想（标题或正文显式包含）
        if self._contains_any(title, self.rules.get('theory_articles', [])) or self._contains_any(body, self.rules.get('theory_articles', [])):
            return True, '理论文章（学习贯彻新思想）'

        # 4) 人民要论、人民论坛（标题命中）
        if self._contains_any(title, self.rules.get('yalun_luntan', [])):
            return True, '人民要论/人民论坛'

        # 5) 特定署名（全文命中）
        if self.matches_signature(text):
            return True, '特定署名文章'

        # 6) 重要讲话、会议、活动、时事的系列评论员文章（标题含评论员，正文含相应词）
        if '评论员' in title and self._contains_any(text, self.rules.get('commentator_series', [])):
            return True, '系列评论员文章'

        # 7) 其他重要文章（仅当标题命中强词汇）
        if self._contains_any(title, self.rules.get('other_important', [])):
            return True, '其他重要文章'

        return False, ''

    def extract_author_and_intro(self, content: str) -> tuple[str, str, str]:
        lines = [l.strip() for l in content.split('\n') if l.strip()]
        author = ''
        intro = ''
        removed_idx = set()

        import re
        patterns = [
            re.compile(r'^(作者|记者|本报记者|通讯员)[:：]\s*(.+)$'),
            re.compile(r'^\(([^)]*记者[^)]*)\)$'),
            re.compile(r'^（([^）]*记者[^）]*)）$'),
        ]

        # 从尾部向前检查最多 5 行
        for i in range(len(lines) - 1, max(-1, len(lines) - 6), -1):
            line = lines[i]
            for pat in patterns:
                m = pat.match(line)
                if m:
                    # 取名称或括号内容作为作者字段
                    author = m.group(2) if m.lastindex and m.lastindex >= 2 else m.group(1)
                    author = author.strip('（）()：:，,。.')
                    removed_idx.add(i)
                    break
            if author:
                break

        # 简单的“作者简介”抓取：尾部小括号整句，长度不超过 60 作为简介
        for i in range(len(lines) - 1, max(-1, len(lines) - 6), -1):
            if i in removed_idx:
                continue
            line = lines[i]
            if (line.startswith('（') and line.endswith('）')) or (line.startswith('(') and line.endswith(')')):
                if 2 <= len(line) <= 60:
                    intro = line
                    removed_idx.add(i)
                    break

        # 清洗简介：去掉前后括号与引导词
        if intro:
            intro = intro.strip('（）()：:，,。.')
            # 去掉常见前缀
            for prefix in ['作者为', '记者为', '本报记者', '通讯员', '记者', '作者']:
                if intro.startswith(prefix):
                    intro = intro[len(prefix):].lstrip('：:，,。 .')
                    break
            intro = intro.strip()

        # 生成清理后的正文
        content_clean = '\n'.join(lines[j] for j in range(len(lines)) if j not in removed_idx)
        return author, intro, content_clean


