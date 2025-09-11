from typing import Dict


class Formatter:
    def __init__(self, keywords_cfg: Dict, max_title_len: int = 40):
        self.keywords_cfg = keywords_cfg
        self.max_title_len = max_title_len

    def format_document(self, meta: Dict, title: str, content: str) -> str:
        # 输出统一为“结构化文本”，供 docx 渲染：
        # 第1行：#TITLE# 标题
        # 第2行：#AUTHOR# 作者（可空）
        # 第3行：#INTRO# 作者简介（可空）
        # 第4行：#SRCDATE# 《来源》（YYYY年MM月DD日）
        # 空行后正文
        y, m, d = meta.get('date','')[:4], meta.get('date','')[4:6], meta.get('date','')[6:8]
        srcdate = f"《{meta.get('source','')}》（{y}年{m}月{d}日)"
        lines = [
            f"#TITLE# {title.strip()}",
            f"#AUTHOR# {meta.get('author','').strip()}",
            f"#INTRO# {meta.get('intro','').strip()}",
            f"#SRCDATE# {srcdate}",
            "",
            content.strip(),
        ]
        return '\n'.join(lines)


