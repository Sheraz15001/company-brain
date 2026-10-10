import React,{useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Menubar} from 'primereact/menubar';
import {Card} from 'primereact/card';
import {Button} from 'primereact/button';
import {Chart} from 'primereact/chart';
import {InputTextarea} from 'primereact/inputtextarea';
import {FileUpload} from 'primereact/fileupload';
import 'primereact/resources/themes/lara-light-blue/theme.css';
import 'primereact/resources/primereact.min.css';
import 'primeicons/primeicons.css';
import './styles.css';
import Home from './pages/Home';
import Sales from './pages/Sales';
import Manufacturing from './pages/Manufacturing';
import Logistics from './pages/Logistics';

function App(){
 const [page,setPage]=useState('Home'); const [question,setQuestion]=useState(''); const [answer,setAnswer]=useState('');
 const menu=['Home','Sales','Manufacturing','Logistics'].map(label=>({label,command:()=>setPage(label)}));
 async function ask(){setAnswer('Thinking...');try{const r=await fetch('http://127.0.0.1:8000/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})});setAnswer((await r.json()).answer)}catch(e){setAnswer('Backend unavailable. Start FastAPI on port 8000.')}}
 return <><Menubar model={menu} start={<span className="brand">🧠 Company Brain</span>} end={<FileUpload mode="basic" name="files" url="http://127.0.0.1:8000/upload" chooseLabel="Upload data" multiple auto/>}/><main>{page==='Home'?<Home onStart={()=>setPage('Sales')}/>:page==='Sales'?<Sales/>:page==='Manufacturing'?<Manufacturing/>:<Logistics/>}<Card title="Ask your Company Brain" className="assistant"><InputTextarea value={question} onChange={e=>setQuestion(e.target.value)} rows={2} placeholder="Ask about sales, production or logistics..."/><Button label="Ask local AI" icon="pi pi-sparkles" onClick={ask}/>{answer&&<p className="answer">{answer}</p>}</Card></main></>;
}
createRoot(document.getElementById('root')).render(<App/>);
