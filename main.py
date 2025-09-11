import argparse
import json
import os
import sys
import datetime
import time

from utils.scheduler import maybe_run_daily
from utils.file_manager import FileManager
from utils.text_processor import TextProcessor
from utils.formatter import Formatter

from crawlers.rmrb_crawler import PeopleDailyCrawler
from crawlers.nfrb_crawler import NanfangDailyCrawler
from crawlers.sztqb_crawler import ShenzhenTequBaoCrawler
from crawlers.xinhua_crawler import XinhuaCrawler
from crawlers.qiushi_crawler import QiushiCrawler


def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def resolve_paths():
    root = os.path.dirname(os.path.abspath(__file__))
    config_dir = os.path.join(root, 'config')
    output_dir = os.path.join(root, 'output')
    return root, config_dir, output_dir


def pick_sources(arg_sources, config_sources):
    if arg_sources:
        return [s.strip() for s in arg_sources.split(',') if s.strip()]
    return config_sources


def ensure_date(arg_date: str | None) -> str:
    if arg_date:
        return arg_date
    return datetime.datetime.now().strftime('%Y%m%d')


def run_once(date_str: str, sources: list[str], cfg: dict, keywords: dict, sources_cfg: dict):
    file_manager = FileManager(cfg.get('output_dir', './output'))
    text_processor = TextProcessor(keywords)
    formatter = Formatter(keywords, max_title_len=cfg.get('filename', {}).get('max_title_len', 40))
    out_fmt = cfg.get('output_format', 'docx')

    for source in sources:
        if source == '人民日报':
            crawler = PeopleDailyCrawler(cfg, sources_cfg.get('人民日报', {}), file_manager, text_processor, formatter)
        elif source == '南方日报':
            crawler = NanfangDailyCrawler(cfg, sources_cfg.get('南方日报', {}), file_manager, text_processor, formatter)
        elif source == '深圳特区报':
            crawler = ShenzhenTequBaoCrawler(cfg, sources_cfg.get('深圳特区报', {}), file_manager, text_processor, formatter)
        elif source == '新华网':
            crawler = XinhuaCrawler(cfg, sources_cfg.get('新华网', {}), file_manager, text_processor, formatter)
        elif source == '求是':
            crawler = QiushiCrawler(cfg, sources_cfg.get('求是', {}), file_manager, text_processor, formatter)
        else:
            if cfg.get('verbose'):
                print(f'[SKIP] 未支持的来源：{source}')
            continue

        try:
            crawler.crawl(date_str)
        except Exception as e:
            print(f'[ERROR] {source} 爬取失败：{e}')


def main():
    parser = argparse.ArgumentParser(description='学习资料多源爬取工具（本地版）')
    parser.add_argument('--date', type=str, help='爬取日期，格式YYYYMMDD（默认今天）')
    parser.add_argument('--sources', type=str, help='来源列表，逗号分隔，如：人民日报,南方日报')
    parser.add_argument('--auto', action='store_true', help='根据配置的 run_time 每日自动运行')
    parser.add_argument('--no-filter', action='store_true', help='调试用：不进行内容筛选，全部保存')
    parser.add_argument('--verbose', action='store_true', help='打印抓取与解析的详细日志')
    args = parser.parse_args()

    root, config_dir, default_output = resolve_paths()

    config_path = os.path.join(config_dir, 'config.json')
    keywords_path = os.path.join(config_dir, 'keywords.json')
    sources_path = os.path.join(config_dir, 'sources.json')

    # 读取配置，若不存在则使用 sample
    cfg = load_json(config_path) if os.path.exists(config_path) else load_json(os.path.join(config_dir, 'config.sample.json'))
    keywords = load_json(keywords_path) if os.path.exists(keywords_path) else load_json(os.path.join(config_dir, 'keywords.sample.json'))
    sources_cfg = load_json(sources_path) if os.path.exists(sources_path) else load_json(os.path.join(config_dir, 'sources.sample.json'))

    date_str = ensure_date(args.date)
    sources = pick_sources(args.sources, cfg.get('sources', []))
    if args.no_filter:
        cfg['no_filter'] = True
    if args.verbose:
        cfg['verbose'] = True

    if args.auto:
        run_time = cfg.get('run_time', '09:00')
        print(f'[INFO] 自动模式启用，每日 {run_time} 运行，来源：{"，".join(sources)}')

        def _job():
            run_once(ensure_date(None), sources, cfg, keywords, sources_cfg)

        maybe_run_daily(run_time, _job)
    else:
        run_once(date_str, sources, cfg, keywords, sources_cfg)


if __name__ == '__main__':
    main()


