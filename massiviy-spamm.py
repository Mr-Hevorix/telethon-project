import asyncio
import random
import aiofiles
from telethon import TelegramClient, errors
from telethon.tl.functions.messages import SendMessageRequest
from config import *
import os
messages = ["Hevorix", "Test", "Hi", "Salom"] * 20

async def send_message_fast(session_file):
    client = TelegramClient(session_file, API_ID, API_HASH)
    
    try:
        await client.connect()
        
        if not await client.is_user_authorized():
            return False
        
        try:
            target = await client.get_input_entity(TARGET_USER)
        except:
            return False
        
        msg = random.choice(messages)
        await client(SendMessageRequest(
            peer=target,
            message=msg,
            no_webpage=True
        ))
        
        return True
        
    except errors.FloodWaitError as e:
        if e.seconds < 30:
            await asyncio.sleep(e.seconds)
            return await send_message_fast(session_file)
        return False
        
    except:
        return False
        
    finally:
        await client.disconnect()

async def worker(queue, results):
    while True:
        session_file = await queue.get()
        if session_file is None:
            break
            
        success = await send_message_fast(session_file)
        results.append(success)
        queue.task_done()

async def main():
    import os
    
    sessions = []
    for root, dirs, files in os.walk('.'):
        for file in files:
            if file.endswith('.session'):
                sessions.append(os.path.join(root, file))
    
    print(f"Found {len(sessions)} sessions")
    
    queue = asyncio.Queue()
    results = []
    
    for session in sessions:
        await queue.put(session)

    workers = []
    for _ in range(min(MAX_CONCURRENT, len(sessions))):
        task = asyncio.create_task(worker(queue, results))
        workers.append(task)
    
    await queue.join()
    
    for _ in range(len(workers)):
        await queue.put(None)
    
    await asyncio.gather(*workers)
    
    successful = sum(results)
    print(f"\n✅ Success: {successful}/{len(sessions)}")
    print(f"⚡ Speed: {len(sessions)/5:.1f} messages/sec (theoretical)")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    

    asyncio.run(main())
