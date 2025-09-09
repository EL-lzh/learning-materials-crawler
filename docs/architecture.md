## 架构与模块关系

### 总体流程
1. 读取 `config.json`，确定日期、来源、输出目录与定时策略；
2. 根据来源加载对应爬虫（`crawlers/*_crawler.py`）；
3. 发起请求，解析列表页与详情页，抽取标题、正文、作者/署名、栏目、发布日期；
4. 调用筛选器（基于 `keywords.json`）过滤出需要的内容；
5. 使用 `utils/formatter.py` 进行公文体例基础格式化与重点标记；
6. 通过 `utils/file_manager.py` 依据“日期/来源”存储为独立文档；
7. 记录日志到 `logs`（可选）。

### 目录与模块
- `crawlers/base_crawler.py`：通用请求、重试、节流、解析骨架
- `crawlers/rmrb_crawler.py`：人民日报爬虫
- `crawlers/nfrb_crawler.py`：南方日报爬虫
- `crawlers/sztqb_crawler.py`：深圳特区报爬虫
- `crawlers/xinhua_crawler.py`：新华网（指定栏目）爬虫
- `crawlers/qiushi_crawler.py`：求是杂志爬虫
- `utils/file_manager.py`：目录创建、命名规范、文件落盘
- `utils/text_processor.py`：关键词匹配、重要性判断
- `utils/formatter.py`：公文体例排版、加粗/下划线标记

### 命名与存储规范
- 目录：`output/YYYYMMDD/` → `YYYYMMDD《来源》/`
- 文件名：`《来源》（YYYY年MM月DD日）标题.txt`
- 每篇文档一个文件，正文前置元信息（来源、日期、栏目、作者/署名、链接）。


