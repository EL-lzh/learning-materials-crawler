import random
import time
import requests
from bs4 import BeautifulSoup


class BaseCrawler:
    def __init__(self, cfg: dict, source_cfg: dict, file_manager, text_processor, formatter):
        self.cfg = cfg
        self.source_cfg = source_cfg
        self.file_manager = file_manager
        self.text_processor = text_processor
        self.formatter = formatter
        self.session = requests.Session()
        self.verbose = bool(cfg.get('verbose'))

    def _delay(self):
        dmin = self.cfg.get('request', {}).get('min_delay_sec', 1)
        dmax = self.cfg.get('request', {}).get('max_delay_sec', 3)
        time.sleep(random.uniform(dmin, dmax))

    def fetch(self, url: str) -> str:
        retries = self.cfg.get('request', {}).get('max_retries', 3)
        timeout = self.cfg.get('request', {}).get('timeout_sec', 15)
        last_err = None
        for i in range(retries):
            try:
                if self.verbose:
                    print(f'[FETCH] GET {url}')
                resp = self.session.get(url, timeout=timeout, headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
                })
                resp.raise_for_status()
                resp.encoding = resp.apparent_encoding
                return resp.text
            except Exception as e:
                last_err = e
                if self.verbose:
                    print(f'[RETRY] {i+1}/{retries} {e}')
                time.sleep(1.5 * (i + 1))
        raise last_err

    @staticmethod
    def soup(html: str) -> BeautifulSoup:
        return BeautifulSoup(html, 'html.parser')

    def crawl(self, date_yyyymmdd: str):
        raise NotImplementedError


