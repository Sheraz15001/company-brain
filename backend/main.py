from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests

app=FastAPI(title='Company Brain API')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])

class Question(BaseModel): question:str

@app.get('/')
def health(): return {'status':'ok','service':'Company Brain API'}

@app.post('/upload')
async def upload(files:list[UploadFile]=File(...)):
    return {'files':[f.filename for f in files],'message':'Upload received'}

@app.post('/ask')
def ask(item:Question):
    try:
        r=requests.post('http://localhost:11434/api/generate',json={'model':'llama3.2','prompt':f'Answer clearly for a small business manager. Question: {item.question}','stream':False},timeout=120)
        r.raise_for_status();return {'answer':r.json().get('response','No answer returned.')}
    except Exception:return {'answer':'Ollama is unavailable. Start Ollama and run: ollama pull llama3.2'}
