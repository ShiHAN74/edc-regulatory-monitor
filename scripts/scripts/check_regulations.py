#!/usr/bin/env python3
"""
EDC Regulatory Monitor
毎日、主要規制機関をチェックして新しい通知があれば検知
"""

import requests
from datetime import datetime
import json
import os
import hashlib

# 監視対象の規制機関
REGULATIONS = {
    'PMDA_GCP': {
        'name': 'GCP（ICH E6）',
        'url': 'https://www.pmda.go.jp/int-activities/int-harmony/ich/0028.html',
    },
    'PMDA_GPSP': {
        'name': 'GPSP',
        'url': 'https://www.pmda.go.jp/safety/',
    },
    'PMDA_ERES': {
        'name': 'ERES指針',
        'url': 'https://www.pmda.go.jp/',
    },
    'PPC_APPI': {
        'name': 'APPI（個人情報保護法）',
        'url': 'https://www.ppc.go.jp/',
    },
    'EC_GDPR': {
        'name': 'GDPR',
        'url': 'https://ec.europa.eu/info/law/law-topic/data-protection_en',
    },
    'FDA_Part11': {
        'name': '21 CFR Part 11',
        'url': 'https://www.fda.gov/drugs/',
    },
    'HHS_HIPAA': {
        'name': 'HIPAA',
        'url': 'https://www.hhs.gov/hipaa/',
    },
    'Digital_Signature': {
        'name': '電子署名法',
        'url': 'https://www.digital.go.jp/policies/digitalsign',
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
            
            content = self.fetch_page(reg_info['url'])
            if content is None:
                print(" ✗")
                continue
            
            current_hash = self.get_page_hash(content)
            current_hashes[reg_id] = current_hash
            
            if reg_id not in previous_hashes:
                print(" ✓ (初回)")
                updates.append({
                    'regulation': reg_info['name'],
                    'status': 'initial',
                    'url': reg_info['url'],
                    'timestamp': datetime.now().isoformat()
                })
            elif previous_hashes[reg_id] != current_hash:
                print(" 🔔 UPDATE")
                updates.append({
                    'regulation': reg_info['name'],
                    'status': 'updated',
                    'url': reg_info['url'],
                    'timestamp': datetime.now().isoformat()
                })
            else:
                print(" ✓")
        
        self.save_current_hashes(current_hashes)
        return updates
    
    def update_knowledge_base(self, updates):
        """ナレッジベースに更新を追記"""
        if not updates:
            print("  更新なし")
            return
        
        print(f"【更新検知】{len(updates)}件")
        
        if os.path.exists(self.kb_file):
            with open(self.kb_file, 'r', encoding='utf-8') as f:
                content = f.read()
        else:
            content = self._create_initial_kb()
        
        for update in updates:
            if update['status'] == 'updated':
                entry = self._create_update_entry(update)
                content = self._append_to_kb(content, entry)
        
        with open(self.kb_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  knowledge_base.md に追記")
    
    def _create_update_entry(self, update):
        """更新エントリを作成"""
        timestamp = datetime.fromisoformat(update['timestamp'])
        formatted_date = timestamp.strftime('%Y年%m月%d日')
        
        return f"""
### 🔔 {update['regulation']} - {formatted_date}

**参照先**: {update['url']}

---
"""
    
    def _append_to_kb(self, content, entry):
        """ナレッジベースにエントリを追記"""
        if '## 最近の更新' in content:
            parts = content.split('## 最近の更新')
            return parts[0] + '## 最近の更新' + entry + parts[1]
        else:
            return content + '\n## 最近の更新\n' + entry
    
    def _create_initial_kb(self):
        """初期ナレッジベースを作成"""
        return """# EDC規制監視ナレッジベース

自動監視開始日: """ + datetime.now().strftime('%Y年%m月%d日') + """

## 最近の更新

(更新はここに追記されます)
"""

def main():
    monitor = RegulatoryMonitor()
    updates = monitor.check_for_updates()
    monitor.update_knowledge_base(updates)
    print("\n✅ チェック完了")

if __name__ == '__main__':
    main()
