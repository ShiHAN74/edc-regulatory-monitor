#!/usr/bin/env python3
"""
EDC Regulatory Monitor
毎日、主要規制機関をチェックして新しい通知があれば検知
"""

import requests
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import hashlib

# 監視対象の規制機関
REGULATIONS = {
    'PMDA_GCP': {
        'name': 'GCP（ICH E6）',
        'url': 'https://www.pmda.go.jp/int-activities/int-harmony/ich/0028.html',
        'keywords': ['GCP', 'ICH E6', 'ガイドライン']
    },
    'PMDA_GPSP': {
        'name': 'GPSP',
        'url': 'https://www.pmda.go.jp/safety/',
        'keywords': ['GPSP', '安全性', '有害事象']
    },
    'PMDA_ERES': {
        'name': 'ERES指針',
        'url': 'https://www.pmda.go.jp/',
        'keywords': ['ERES', '電子記録', '電子署名']
    },
    'PPC_APPI': {
        'name': 'APPI（個人情報保護法）',
        'url': 'https://www.ppc.go.jp/',
        'keywords': ['個人情報保護法', 'APPI', '改正', 'ガイドライン']
    },
    'EC_GDPR': {
        'name': 'GDPR',
        'url': 'https://ec.europa.eu/info/law/law-topic/data-protection_en',
        'keywords': ['GDPR', 'データ保護', 'EU']
    },
    'FDA_Part11': {
        'name': '21 CFR Part 11',
        'url': 'https://www.fda.gov/drugs/',
        'keywords': ['Part 11', '電子記録', '電子署名']
    },
    'HHS_HIPAA': {
        'name': 'HIPAA',
        'url': 'https://www.hhs.gov/hipaa/',
        'keywords': ['HIPAA', 'PHI', '医療情報']
    },
    'Digital_Signature': {
        'name': '電子署名法',
        'url': 'https://www.digital.go.jp/policies/digitalsign',
        'keywords': ['電子署名', '認定', 'Q&A']
    }
}

class RegulatoryMonitor:
    def __init__(self):
        self.kb_file = 'knowledge_base.md'
        self.hash_file = '.regulation_hashes.json'
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (EDC Regulatory Monitor)'
        })
    
    def fetch_page(self, url):
        """URLのコンテンツを取得"""
        try:
            response = self.session.get(url, timeout=10)
            response.encoding = 'utf-8'
            return response.text
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def get_page_hash(self, content):
        """ページコンテンツのハッシュを計算"""
        if content is None:
            return None
        return hashlib.md5(content.encode()).hexdigest()
    
    def load_previous_hashes(self):
        """前回のハッシュを読み込む"""
        if os.path.exists(self.hash_file):
            with open(self.hash_file, 'r') as f:
                return json.load(f)
        return {}
    
    def save_current_hashes(self, hashes):
        """現在のハッシュを保存"""
        with open(self.hash_file, 'w') as f:
            json.dump(hashes, f, indent=2)
    
    def check_for_updates(self):
        """各規制機関の更新をチェック"""
        previous_hashes = self.load_previous_hashes()
        current_hashes = {}
        updates = []
        
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 規制チェック開始")
        
        for reg_id, reg_info in REGULATIONS.items():
            print(f"  チェック中: {reg_info['name']}...", end='')
