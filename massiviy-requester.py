import asyncio
import random
import os
import sys
from telethon import TelegramClient, errors
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest

# Sozlamalar
API_ID = 22210367
API_HASH = "29a1097b9da5f9a6e8bafaaee6dc6ae4"
MAX_CONCURRENT = 10

class TelegramChannelJoiner:
    def __init__(self):
        self.results = {'success': 0, 'failed': 0}
    
    def find_sessions(self):
        """Session fayllarini topish"""
        sessions = []
        for root, _, files in os.walk('.'):
            for file in files:
                if file.endswith('.session'):
                    sessions.append(os.path.join(root, file))
        return sessions
    
    def get_channel_from_url(self, url):
        """URL dan kanal identifikatorini olish"""
        url = url.strip()
        
        if url.startswith('@'):  # Username
            return {'type': 'username', 'value': url}
        
        elif 't.me/' in url:  # t.me linki
            path = url.split('t.me/')[1]
            
            if path.startswith('+') or 'joinchat/' in path:  # Shaxsiy kanal
                if 'joinchat/' in path:
                    invite_hash = path.split('joinchat/')[-1]
                else:
                    invite_hash = path.lstrip('+')
                return {'type': 'private', 'value': invite_hash}
            
            else:  # Oddiy kanal
                username = path.split('/')[0]
                if username.startswith('+'):
                    username = username[1:]
                return {'type': 'username', 'value': f'@{username}'}
        
        return None
    
    async def join_with_session(self, session_file, channel_info):
        """Bitta session bilan kanalga qo'shilish"""
        client = TelegramClient(session_file, API_ID, API_HASH)
        session_name = os.path.basename(session_file)
        
        try:
            await client.connect()
            
            if not await client.is_user_authorized():
                print(f"❌ {session_name}: Avtorizatsiyadan o'tmagan")
                return False
            
            if channel_info['type'] == 'username':
                entity = await client.get_entity(channel_info['value'])
                await client(JoinChannelRequest(channel=entity))
                print(f"✅ {session_name}: {channel_info['value']} ga qo'shildi")
            
            elif channel_info['type'] == 'private':
                await client(ImportChatInviteRequest(hash=channel_info['value']))
                print(f"✅ {session_name}: Shaxsiy kanalga qo'shildi")
            
            await asyncio.sleep(random.uniform(1, 2))
            return True
            
        except errors.UserAlreadyParticipantError:
            print(f"⚠️ {session_name}: Oldin qo'shilgan")
            return True
        except errors.FloodWaitError as e:
            if e.seconds < 30:
                print(f"⏳ {session_name}: {e.seconds}s kutish")
                await asyncio.sleep(e.seconds)
                return await self.join_with_session(session_file, channel_info)
            print(f"❌ {session_name}: Uzoq kutish ({e.seconds}s)")
            return False
        except Exception as e:
            print(f"❌ {session_name}: {type(e).__name__}")
            return False
        finally:
            await client.disconnect()
    
    async def process_channel(self, channel_url):
        """Bitta kanalni barcha sessionlar bilan qayta ishlash"""
        print(f"\n{'='*50}")
        print(f"KANAL: {channel_url}")
        print(f"{'='*50}")
        
        channel_info = self.get_channel_from_url(channel_url)
        if not channel_info:
            print("❌ Noto'g'ri URL formati")
            return
        
        sessions = self.find_sessions()
        if not sessions:
            print("❌ Session fayllari topilmadi!")
            return
        
        print(f"📂 {len(sessions)} ta session topildi")
        
        # Parallel ishlash
        tasks = []
        batch_size = 0
        
        for i, session in enumerate(sessions, 1):
            task = asyncio.create_task(self.join_with_session(session, channel_info))
            tasks.append(task)
            batch_size += 1
            
            if batch_size >= MAX_CONCURRENT or i == len(sessions):
                print(f"\n⚡ {batch_size} ta session bir vaqtda ishlayapti...")
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for result in batch_results:
                    if result is True:
                        self.results['success'] += 1
                    elif result is False:
                        self.results['failed'] += 1
                
                tasks = []
                batch_size = 0
                
                if i < len(sessions):
                    await asyncio.sleep(2)
        
        print(f"\n📊 {channel_url}: {self.results['success']}✅ {self.results['failed']}❌")
    
    async def run(self):
        print("⚡ TELEGRAM CHANNEL JOINER")
        print("="*50)
        
        urls = []
        
        if len(sys.argv) > 1: 
            urls = sys.argv[1:]
            print(f"\nArgumentdan olingan {len(urls)} ta kanal:")
            for url in urls:
                print(f"  • {url}")
        else:  
            print("\nKanal linklarini kiriting (har biri yangi qatorda, tugatish uchun 'done'):")
            while True:
                try:
                    url = input().strip()
                    if url.lower() == 'done':
                        break
                    if url:
                        urls.append(url)
                except EOFError:
                    break
        
        if not urls:
            urls = [
                '@hevorix',
                'https://t.me/+g7TOHWGb7i8yZjFi',
                't.me/hevorix'
            ]
            print(f"\nStandart kanallar ishlatilmoqda:")
            for url in urls:
                print(f"  • {url}")
        for i, url in enumerate(urls, 1):
            self.results = {'success': 0, 'failed': 0}
            
            await self.process_channel(url)
            
            if i < len(urls):
                wait = 5
                print(f"\n⏳ Keyingi kanalga o'tish {wait} soniya...")
                await asyncio.sleep(wait)
        
        print(f"\n{'='*50}")
        print("✅ BARCHA KANALLAR TAYYOR!")
        print("="*50)

def main():
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    joiner = TelegramChannelJoiner()
    asyncio.run(joiner.run())

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Dastur to'xtatildi")
    except Exception as e:
        print(f"\n\n❌ Xato: {e}")
