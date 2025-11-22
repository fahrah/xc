import requests
import time
import os
import json
import urllib.parse
import random
import threading
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

class XCXWalletBot:
    def __init__(self):
        self.url = "https://app.xcxwallet.com/api/add_hourly_reward.php"
        self.accounts = self.load_accounts()
        self.mode = self.select_mode()
        self.lock = threading.Lock()
        
        if not self.accounts:
            raise ValueError("Tidak ada akun yang ditemukan")

    def select_mode(self):
        print("\n" + "="*50)
        print("🤖 PILIH MODE CLAIM")
        print("="*50)
        print("1. Normal Mode - Claim setiap 1 jam 1 menit")
        print("2. Fast Mode - Claim setiap 3 detik dengan Multi-Thread")
        
        while True:
            try:
                choice = input("\nPilih mode (1-2): ").strip()
                if choice == "1":
                    return "normal"
                elif choice == "2":
                    return "fast"
                else:
                    print("Pilihan tidak valid. Silakan pilih 1 atau 2.")
            except KeyboardInterrupt:
                print("\nBot dihentikan")
                exit()

    def load_accounts(self):
        accounts = []
        env_vars = dict(os.environ)
        
        for key, value in env_vars.items():
            if key.startswith('INIT_DATA_'):
                account_name = key.replace('INIT_DATA_', '')
                accounts.append({
                    'name': account_name,
                    'init_data': value,
                    'user_id': self.parse_user_id(value),
                    'status': 'Waiting first claim',
                    'last_claim': 'Never',
                    'success_count': 0,
                    'fail_count': 0
                })
                print(f"{account_name} loaded")
        
        print(f"Total {len(accounts)} accounts ready")
        return accounts

    def parse_user_id(self, init_data):
        try:
            decoded = urllib.parse.unquote(init_data)
            user_start = decoded.find('"id":') + 5
            user_end = decoded.find(',', user_start)
            return decoded[user_start:user_end].strip()
        except:
            return "unknown"

    def claim_reward(self, account):
        payload = {
            "user_id": int(account['user_id']) if account['user_id'].isdigit() else 0,
            "reward": 0.04,
            "init_data": account['init_data']
        }

        headers = {
            'authority': 'app.xcxwallet.com',
            'accept': '*/*',
            'content-type': 'application/json',
            'origin': 'https://app.xcxwallet.com',
            'referer': 'https://app.xcxwallet.com/index.php',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        try:
            response = requests.post(self.url, json=payload, headers=headers, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('ok'):
                    with self.lock:
                        account['status'] = 'Claimed'
                        account['last_claim'] = datetime.now().strftime('%H:%M:%S')
                        account['success_count'] += 1
                    return True, result.get('message', 'Success')
                else:
                    error_msg = result.get('message', '').lower()
                    if 'already' in error_msg or 'wait' in error_msg:
                        with self.lock:
                            account['status'] = 'Already claimed'
                            account['last_claim'] = datetime.now().strftime('%H:%M:%S')
                        return True, 'Already claimed'
                    else:
                        with self.lock:
                            account['status'] = 'Failed'
                            account['fail_count'] += 1
                        return False, result.get('message', 'Unknown error')
            else:
                with self.lock:
                    account['status'] = 'HTTP Error'
                    account['fail_count'] += 1
                return False, f"HTTP {response.status_code}"
                
        except Exception as e:
            with self.lock:
                account['status'] = 'Error'
                account['fail_count'] += 1
            return False, str(e)

    def claim_account_thread(self, account, results):
        success, message = self.claim_reward(account)
        results.append((account['name'], success, message))

    def display_status(self):
        print(f"\n{datetime.now().strftime('%H:%M:%S')} - Status:")
        print("=" * 60)
        
        total_success = 0
        total_fail = 0
        
        for account in self.accounts:
            status_icon = "✅" if account['status'] == 'Claimed' else "⏭️" if account['status'] == 'Already claimed' else "❌"
            print(f"{status_icon} {account['name']:12} | {account['status']:15} | Last: {account['last_claim']:8} | ✅{account['success_count']:2} | ❌{account['fail_count']:2}")
            total_success += account['success_count']
            total_fail += account['fail_count']
        
        print("=" * 60)
        print(f"TOTAL: ✅{total_success} | ❌{total_fail}")

    def run_normal_mode(self):
        print("\n" + "="*50)
        print("MODE NORMAL - Claim setiap 1 jam 1 menit")
        print("="*50)
        
        cycle = 0
        
        try:
            while True:
                cycle += 1
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                print(f"\nCYCLE #{cycle} - {current_time}")
                
                for account in self.accounts:
                    print(f"Processing {account['name']}...", end=" ")
                    
                    success, message = self.claim_reward(account)
                    
                    if success:
                        if 'already' in message.lower():
                            print("Already claimed")
                        else:
                            print("Claimed")
                    else:
                        print("Failed")
                    
                    time.sleep(random.uniform(1, 2))
                
                self.display_status()
                
                wait_time = 3660
                print(f"\nNext cycle in {wait_time//60} minutes...")
                
                for i in range(wait_time, 0, -30):
                    mins = i // 60
                    secs = i % 60
                    if mins > 0:
                        print(f"{mins:2d} minutes {secs:2d} seconds remaining...", end='\r')
                    else:
                        print(f"{secs:2d} seconds remaining...", end='\r')
                    time.sleep(30)
                        
        except KeyboardInterrupt:
            print(f"\n\nBot dihentikan oleh user")
            self.display_status()

    def run_fast_mode(self):
        print("\n" + "="*50)
        print("FAST MODE - Claim setiap 3 detik dengan Multi-Thread")
        print("="*50)
        print("WARNING: Mode ini sangat mengerikan nyooo!")
        
        cycle = 0
        
        try:
            while True:
                cycle += 1
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                print(f"\nBATCH #{cycle} - {current_time}")
                
                threads = []
                results = []
                
                for account in self.accounts:
                    thread = threading.Thread(
                        target=self.claim_account_thread, 
                        args=(account, results)
                    )
                    threads.append(thread)
                    thread.start()
                
                for thread in threads:
                    thread.join()
                
                for name, success, message in results:
                    if success:
                        if 'already' in message.lower():
                            print(f"{name}: Already claimed")
                        else:
                            print(f"{name}: Claimed")
                    else:
                        print(f"{name}: Failed")
                
                self.display_status()
                
                print(f"\nNext batch in 3 seconds...")
                for i in range(3, 0, -1):
                    print(f"{i} seconds remaining...", end='\r')
                    time.sleep(1)
                        
        except KeyboardInterrupt:
            print(f"\n\nBot dihentikan oleh user")
            self.display_status()

    def run(self):
        if self.mode == "normal":
            self.run_normal_mode()
        else:
            self.run_fast_mode()

if __name__ == "__main__":
    try:
        bot = XCXWalletBot()
        bot.run()
    except Exception as e:
        print(f"Error: {str(e)}")