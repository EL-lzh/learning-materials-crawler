import os
import re
import shutil
from typing import Optional
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_COLOR_INDEX
from docx.oxml.shared import OxmlElement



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

    def build_filename(self, source: str, date_yyyymmdd: str, title: str, *, max_title_len: int = 40, ext: str = 'txt') -> str:
        y, m, d = date_yyyymmdd[:4], date_yyyymmdd[4:6], date_yyyymmdd[6:8]
        date_hans = f"{y}年{m}月{d}日"
        title_clean = self.sanitize_title(title, max_len=max_title_len)
        return f"《{source}》（{date_hans}）{title_clean}.{ext}"

    def save_article(self, dest_dir: str, filename: str, content: str, *, fmt: str = 'txt'):
        path = os.path.join(dest_dir, filename)
        if fmt == 'txt':
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return path
        if fmt == 'docx':
            doc = Document()

            # 页面与基础样式
            section = doc.sections[0]
            section.top_margin = Cm(3.7)
            section.bottom_margin = Cm(3.5)
            section.left_margin = Cm(2.8)
            section.right_margin = Cm(2.6)
            # A4 纸张
            section.page_width = Cm(21.0)
            section.page_height = Cm(29.7)
            # 页眉/页脚距离
            section.header_distance = Cm(1.5)
            section.footer_distance = Cm(1.75)

            style = doc.styles['Normal']
            style.font.name = '宋体'
            style._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            style.font.size = Pt(12)

            # 文档网格参数：每行42字、每页40行（直接属性设置）
            # 文档网格：设置到当前节的 sectPr（页面设置对话框可见）
            sectPr = section._sectPr
            docGrid = None
            for child in sectPr.iterchildren():
                if child.tag == qn('w:docGrid'):
                    docGrid = child
                    break
            if docGrid is None:
                docGrid = OxmlElement('w:docGrid')
                sectPr.append(docGrid)
            docGrid.set(qn('w:type'), 'linesAndChars')
            # 直接设置属性为指定行/字符网格
            docGrid.set(qn('w:charSpace'), '42')
            docGrid.set(qn('w:linePitch'), '40')

            # 页脚页码（居中）
            footer = section.footer
            if footer and (not footer.paragraphs or not footer.paragraphs[0].text):
                p = footer.add_paragraph()
            else:
                p = footer.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # 插入 PAGE 域
            fld = OxmlElement('w:fldSimple')
            fld.set(qn('w:instr'), 'PAGE')
            r = OxmlElement('w:r')
            t = OxmlElement('w:t')
            t.text = ''
            r.append(t)
            fld.append(r)
            p._p.append(fld)

            def add_formatted_paragraph(text: str, *, is_title: bool = False, is_author: bool = False, is_srcdate: bool = False, is_body: bool = False):
                p = doc.add_paragraph()

                def _set_first_line_chars(paragraph, chars: int):
                    # 设置首行缩进为字符单位（1 字符 = 100 单位）
                    pPr = paragraph._p.get_or_add_pPr()
                    ind = pPr.ind
                    if ind is None:
                        ind = OxmlElement('w:ind')
                        pPr.append(ind)
                    # 移除基于磅/厘米的首行缩进
                    if ind.get(qn('w:firstLine')) is not None:
                        ind.attrib.pop(qn('w:firstLine'))
                    ind.set(qn('w:firstLineChars'), str(max(0, chars * 100)))

                def _disable_widow_control(paragraph):
                    # 关闭孤行控制
                    pPr = paragraph._p.get_or_add_pPr()
                    # 查找或创建 widowControl 元素
                    wid = None
                    for child in pPr.iterchildren():
                        if child.tag == qn('w:widowControl'):
                            wid = child
                            break
                    if wid is None:
                        wid = OxmlElement('w:widowControl')
                        pPr.append(wid)
                    wid.set(qn('w:val'), '0')

                def _snap_to_grid(paragraph, enable: bool = True):
                    pPr = paragraph._p.get_or_add_pPr()
                    stg = None
                    for child in pPr.iterchildren():
                        if child.tag == qn('w:snapToGrid'):
                            stg = child
                            break
                    if stg is None:
                        stg = OxmlElement('w:snapToGrid')
                        pPr.append(stg)
                    stg.set(qn('w:val'), '1' if enable else '0')

                if is_title:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.line_spacing = Pt(28)
                    _disable_widow_control(p)
                    _snap_to_grid(p, True)
                elif is_body:
                    # 正文：首行缩进两个字符
                    _set_first_line_chars(p, 2)
                    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.line_spacing = Pt(28)
                    _disable_widow_control(p)
                    _snap_to_grid(p, True)
                elif is_author or is_srcdate:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.line_spacing = Pt(28)
                    _disable_widow_control(p)
                    _snap_to_grid(p, True)

                # 解析行内标记：**加粗**、__下划线__、==标黄==、[[STRONG]]...[[/STRONG]]
                i = 0
                n = len(text)
                while i < n:
                    # 查找最早的标记
                    next_idxs = []
                    for token in ('**', '__', '==', '[[STRONG]]'):
                        j = text.find(token, i)
                        if j != -1:
                            next_idxs.append((j, token))
                    if not next_idxs:
                        run = p.add_run(text[i:])
                        if is_title:
                            run.font.name = '方正小标宋简体'
                            run._element.rPr.rFonts.set(qn('w:eastAsia'), '方正小标宋简体')
                            run.font.size = Pt(22)  # 二号≈22pt
                        elif is_author or is_srcdate:
                            run.font.name = '楷体_GB2312'
                            run._element.rPr.rFonts.set(qn('w:eastAsia'), '楷体_GB2312')
                            run.font.size = Pt(16)  # 三号≈16pt
                        elif is_body:
                            run.font.name = '仿宋_GB2312'
                            run._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋_GB2312')
                            run.font.size = Pt(16)
                        break
                    j, token = min(next_idxs, key=lambda x: x[0])
                    # 先添加普通文本
                    if j > i:
                        r0 = p.add_run(text[i:j])
                        if is_title:
                            r0.font.name = '方正小标宋简体'
                            r0._element.rPr.rFonts.set(qn('w:eastAsia'), '方正小标宋简体')
                            r0.font.size = Pt(22)
                        elif is_author or is_srcdate:
                            r0.font.name = '楷体_GB2312'
                            r0._element.rPr.rFonts.set(qn('w:eastAsia'), '楷体_GB2312')
                            r0.font.size = Pt(16)
                        elif is_body:
                            r0.font.name = '仿宋_GB2312'
                            r0._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋_GB2312')
                            r0.font.size = Pt(16)
                    # 查找结束标记
                    if token == '[[STRONG]]':
                        end_token = '[[/STRONG]]'
                        k = text.find(end_token, j + len(token))
                    else:
                        k = text.find(token, j + len(token))
                    if k == -1:
                        # 无闭合，按普通文本
                        r1 = p.add_run(text[j:])
                        if is_title:
                            r1.font.name = '方正小标宋简体'
                            r1._element.rPr.rFonts.set(qn('w:eastAsia'), '方正小标宋简体')
                            r1.font.size = Pt(22)
                        elif is_author or is_srcdate:
                            r1.font.name = '楷体_GB2312'
                            r1._element.rPr.rFonts.set(qn('w:eastAsia'), '楷体_GB2312')
                            r1.font.size = Pt(16)
                        elif is_body:
                            r1.font.name = '仿宋_GB2312'
                            r1._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋_GB2312')
                            r1.font.size = Pt(16)
                        break
                    if token == '[[STRONG]]':
                        inner = text[j + len('[[STRONG]]'):k]
                    else:
                        inner = text[j + len(token):k]
                    # 正文样式：strong 段落黑体三号；其余仿宋三号
                    r = p.add_run(inner)
                    if is_title:
                        r.font.name = '方正小标宋简体'
                        r._element.rPr.rFonts.set(qn('w:eastAsia'), '方正小标宋简体')
                        r.font.size = Pt(22)
                    elif is_author or is_srcdate:
                        r.font.name = '楷体_GB2312'
                        r._element.rPr.rFonts.set(qn('w:eastAsia'), '楷体_GB2312')
                        r.font.size = Pt(16)
                    elif is_body:
                        if token == '[[STRONG]]':
                            r.font.name = '黑体'
                            r._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
                            r.font.size = Pt(16)
                        else:
                            r.font.name = '仿宋_GB2312'
                            r._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋_GB2312')
                            r.font.size = Pt(16)
                    i = k + (len('[[/STRONG]]') if token == '[[STRONG]]' else len(token))

            # 解析结构化文本
            lines = content.split('\n')
            title_line = ''
            author_line = ''
            intro_line = ''
            srcdate_line = ''
            body_lines = []

            for line in lines:
                if line.startswith('#TITLE# '):
                    title_line = line.replace('#TITLE# ', '', 1)
                elif line.startswith('#AUTHOR# '):
                    author_line = line.replace('#AUTHOR# ', '', 1).strip()
                elif line.startswith('#INTRO# '):
                    intro_line = line.replace('#INTRO# ', '', 1).strip()
                elif line.startswith('#SRCDATE# '):
                    srcdate_line = line.replace('#SRCDATE# ', '', 1)
                else:
                    body_lines.append(line)

            if title_line:
                add_formatted_paragraph(title_line, is_title=True)
            if author_line:
                add_formatted_paragraph(author_line, is_author=True)
            if intro_line:
                add_formatted_paragraph(intro_line, is_author=True)
            if srcdate_line:
                add_formatted_paragraph(srcdate_line, is_srcdate=True)
            # 正文（去重：去掉与标题/作者/来源日期相同的行或完全匹配《...》（YYYY年..）的行）
            import re as _re
            date_pat = _re.compile(r'^《.+?》（\d{4}年\d{2}月\d{2}日）$')
            for bl in body_lines:
                bl_strip = bl.strip()
                if not bl_strip:
                    add_formatted_paragraph(bl, is_body=True)
                    continue
                if title_line and bl_strip == title_line:
                    continue
                if author_line and bl_strip == author_line:
                    continue
                if srcdate_line and bl_strip == srcdate_line:
                    continue
                if date_pat.match(bl_strip):
                    continue
                add_formatted_paragraph(bl, is_body=True)

            doc.save(path)
            return path
        # 默认回退
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return path


