from typing import Dict


class Formatter:
    def __init__(self, keywords_cfg: Dict, max_title_len: int = 40):
        self.keywords_cfg = keywords_cfg
        self.max_title_len = max_title_len

    def format_document(self, meta: Dict, title: str, content: str) -> str:
        lines = []
        lines.append(title.strip())
        lines.append('')
        lines.append(f"来源：{meta.get('source','')}  日期：{meta.get('date','')}  栏目：{meta.get('column','')}")
        if meta.get('author'):
            lines.append(f"作者/署名：{meta.get('author')}")
        if meta.get('url'):
            lines.append(f"链接：{meta.get('url')}")
        lines.append('')
        lines.append(content.strip())
        return '\n'.join(lines)


