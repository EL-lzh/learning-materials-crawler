# 学习资料多源爬取工具（本地版）

本项目是一个简单的本地命令行工具，用于按工作日从指定权威来源爬取学习资料，并按公文体例进行基础格式化与归档。支持来源：`人民日报`、`南方日报`、`深圳特区报`、`新华网（指定栏目）`、`求是`。

## 功能
- 每日按配置的时间抓取指定来源
- 关键词/署名/栏目规则筛选
- 输出为独立文档，按照“日期/来源”分目录
- 文件命名规范：《来源》（YYYY年MM月DD日）标题（可截断）

## 安装
1. 安装 Python 3.9+
2. 安装依赖
```
pip install -r requirements.txt
```

## 使用
- 手动运行（指定日期与来源）：
```
python main.py --date 20250217 --sources 人民日报,南方日报
```
- 按配置自动在每天 09:00 运行：
```
python main.py --auto
```

## 目录结构
```
learning-materials-crawler/
  ├─ main.py
  ├─ crawlers/
  ├─ utils/
  ├─ config/
  │   ├─ config.sample.json
  │   ├─ keywords.sample.json
  │   └─ sources.sample.json
  ├─ output/
  │   └─ 20250217/
  │       ├─ 20250217《人民日报》/
  │       └─ 20250217《南方日报》/
  └─ docs/
```

## 配置
复制 `config/*.sample.json` 为实际配置文件并按需修改：
- `config.json`：通用设置（输出目录、定时、来源列表）
- `keywords.json`：关键词、署名、栏目筛选规则
- `sources.json`：各来源入口地址与解析规则（可根据网站改版调整）

## 注意事项
- 合理设置抓取间隔，避免触发反爬；
- 网站结构可能变动，`sources.json` 的选择器需根据实际页面更新；
- 内容仅用于交流学习。


