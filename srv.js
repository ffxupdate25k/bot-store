const http=require('http'),fs=require('fs'),crypto=require('crypto');
const {BOT_TOKEN,TBC_WEBHOOK_URL,API_SECRET,PORT=3000}=process.env;
const hmac=(k,d)=>crypto.createHmac('sha256',k).update(d);
function user(init){
  const p=new URLSearchParams(init),hash=p.get('hash')||'';p.delete('hash');
  const check=[...p].map(([k,v])=>k+'='+v).sort().join('\n');
  const good=hmac(hmac('WebAppData',BOT_TOKEN).digest(),check).digest('hex');
  if(hash.length!==64||!crypto.timingSafeEqual(Buffer.from(hash),Buffer.from(good)))return null;
  if(Date.now()/1000-p.get('auth_date')>86400)return null;
  return JSON.parse(p.get('user'));
}
// Telebot Creator may wrap the webhook reply, so look for our "bs" key at any depth
function find(v){
  if(typeof v==='string'){try{v=JSON.parse(v)}catch{return}}
  if(!v||typeof v!=='object')return;
  if(v.bs)return v.bs;
  for(const x of Object.values(v)){const r=find(x);if(r)return r}
}
const send=(res,code,body,type='application/json')=>{res.writeHead(code,{'Content-Type':type,'Cache-Control':'no-store'});res.end(type==='application/json'?JSON.stringify(body):body)};
// Permanent endpoint: POST /access/create  {"app":"xmas1","user":"123456789","order":"TEST-1"}
// The API key and the apps are managed in the store's admin panel, so the bot checks and forwards the call.
function access(req,res){
  let raw='';
  req.on('data',c=>{raw+=c;if(raw.length>2000)req.destroy()});
  req.on('end',async()=>{
    let b;
    try{b=JSON.parse(raw);if(!b||typeof b!=='object')throw 0}catch{return send(res,400,{ok:false,error:'Invalid request.'})}
    try{
      const r=await fetch(TBC_WEBHOOK_URL,{method:'POST',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(90000),
        body:JSON.stringify({secret:API_SECRET,uid:'0',a:'access',p:{key:String(req.headers['x-api-key']||''),app:b.app,user:b.user,order:b.order}})});
      const out=find(await r.text());
      if(!out)return send(res,502,{ok:false,error:'The bot did not answer.'});
      send(res,out.ok?200:400,out);
    }catch(e){console.log('access:',e.message);send(res,502,{ok:false,error:'Could not reach the bot.'})}
  });
}
// Apps confirm a key sent to them really came from this store.
function keycheck(req,res){
  let raw='';
  req.on('data',c=>{raw+=c;if(raw.length>2000)req.destroy()});
  req.on('end',async()=>{
    try{
      const key=String(JSON.parse(raw).key||'');
      const r=await fetch(TBC_WEBHOOK_URL,{method:'POST',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(60000),body:JSON.stringify({secret:API_SECRET,uid:'0',a:'keycheck',p:{key}})});
      send(res,200,{ok:find(await r.text())?.ok===true});
    }catch{send(res,502,{ok:false})}
  });
}
// Telegram photos only. The bot token never leaves this server.
async function photo(id){
  const f=await(await fetch(`https://api.telegram.org/bot${BOT_TOKEN}/getFile?file_id=${encodeURIComponent(id)}`)).json();
  if(!f.ok||!f.result.file_path.startsWith('photos/'))throw new Error('Not a photo');
  return Buffer.from(await(await fetch(`https://api.telegram.org/file/bot${BOT_TOKEN}/${f.result.file_path}`)).arrayBuffer());
}
function img64(req,res){
  let raw='';
  req.on('data',c=>{raw+=c;if(raw.length>5000)req.destroy()});
  req.on('end',async()=>{
    try{
      const b=JSON.parse(raw);
      if(!API_SECRET||b.secret!==API_SECRET)return send(res,401,{error:'No'});
      send(res,200,{images:await Promise.all(b.ids.slice(0,6).map(async i=>(await photo(i)).toString('base64')))});
    }catch{send(res,400,{images:[]})}
  });
}
// Admin only: send a prepared app zip back to the admin's chat.
function sendZip(req,res){
  const u=user(decodeURIComponent(req.headers['x-init-data']||''));
  if(!u||!['7995243814','7710195409'].includes(String(u.id)))return send(res,403,{error:'Admin only.'});
  const parts=[];let n=0;
  req.on('data',c=>{n+=c.length;if(n>20e6)req.destroy();else parts.push(c)});
  req.on('end',async()=>{
    try{
      const fd=new FormData();fd.append('chat_id',u.id);fd.append('document',new Blob(parts),'app-with-store-access.zip');
      const t=await(await fetch(`https://api.telegram.org/bot${BOT_TOKEN}/sendDocument`,{method:'POST',body:fd})).json();
      send(res,t.ok?200:502,{ok:t.ok});
    }catch{send(res,502,{ok:false})}
  });
}
http.createServer((req,res)=>{
  const path=req.url.split('?')[0];
  if(req.method==='GET'&&(path==='/'||path==='/index.html'))return send(res,200,fs.readFileSync(__dirname+'/index.html'),'text/html; charset=utf-8');
  if(req.method==='POST'&&path==='/access/create')return access(req,res);
  if(req.method==='POST'&&path==='/zip')return sendZip(req,res);
  if(req.method==='GET'&&path==='/grant-template.js')return send(res,200,fs.readFileSync(__dirname+'/grant-template.js'),'text/javascript');
  if(req.method==='POST'&&path==='/img64')return img64(req,res);
  if(req.method==='GET'&&path==='/img')return photo(new URL(req.url,'http://x').searchParams.get('f')||'').then(b=>send(res,200,b,'image/jpeg'),()=>send(res,404,{error:'Not found'}));
  if(req.method==='POST'&&path==='/key/check')return keycheck(req,res);
  if(req.method!=='POST'||path!=='/api')return send(res,404,{error:'Not found'});
  let raw='';
  req.on('data',c=>{raw+=c;if(raw.length>600000)req.destroy()});
  req.on('end',async()=>{
    try{
      if(!BOT_TOKEN||!TBC_WEBHOOK_URL||!API_SECRET)return send(res,500,{error:'Server is missing BOT_TOKEN, TBC_WEBHOOK_URL or API_SECRET.'});
      const {initData,a,p}=JSON.parse(raw),u=user(initData||'');
      if(!u)return send(res,401,{error:'Close the app and open it again from the bot.'});
      if(a==='upload'){
        if(!['7995243814','7710195409'].includes(String(u.id)))return send(res,403,{error:'Admin only.'});
        const fd=new FormData();fd.append('chat_id',u.id);fd.append('photo',new Blob([Buffer.from(p.data,'base64')],{type:'image/jpeg'}),'s.jpg');
        const t=await(await fetch(`https://api.telegram.org/bot${BOT_TOKEN}/sendPhoto`,{method:'POST',body:fd})).json();
        return t.ok?send(res,200,{id:t.result.photo.pop().file_id}):send(res,502,{error:'Upload failed.'});
      }
      const r=await fetch(TBC_WEBHOOK_URL,{method:'POST',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(90000),
        body:JSON.stringify({secret:API_SECRET,uid:String(u.id),name:u.first_name||'',a,p:p||{}})});
      const text=await r.text(),out=find(text);
      if(!out){console.log('Unexpected bot reply',r.status,text.slice(0,500));return send(res,502,{error:'The bot did not answer. Check that it is running and /web_api is saved.'})}
      send(res,200,out);
    }catch(e){console.log(e.message);send(res,500,{error:'Could not reach the bot. Try again.'})}
  });
}).listen(PORT,()=>console.log('Bot Store on '+PORT));
