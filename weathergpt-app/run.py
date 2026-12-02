import os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'.deps'))
os.chdir(root)
from dotenv import load_dotenv
load_dotenv(root/'.env')
import uvicorn
if __name__=='__main__':
    uvicorn.run('backend.app:app',host='127.0.0.1',port=int(os.getenv('WEATHERGPT_PORT','8780')),log_level='warning')
