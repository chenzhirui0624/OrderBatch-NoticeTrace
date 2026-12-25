// Capture actual browser states offline. The pointer and captions are presentation aids.
// node screencast.cjs RESULTS NEW_DIRECTORY [BROWSER_BINARY] [FFMPEG]
const fs=require('node:fs'),path=require('node:path'),{chromium}=require('playwright'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url'),{spawn}=require('node:child_process'),{once}=require('node:events');
const [results,out,executablePath,ffmpeg]=process.argv.slice(2),cue=require('./video_cues.json'),fps=24;
const file=x=>path.resolve(out,x),time=f=>new Date(Math.round(f*1000/fps)).toISOString().slice(11,23).replace('.',',');
(async()=>{
 fs.mkdirSync(file(''));
 const b=await chromium.launch({headless:true,executablePath});
 let encoder;
 try{
   const options={deviceScaleFactor:1.6,locale:'en-GB',offline:true},w=1200;
   const p=await b.newPage({viewport:{width:w,height:765},...options}),c=await b.newPage({viewport:{width:w,height:900},...options});
   const issues=[];for(const a of [p,c]){a.setDefaultTimeout(4800);a.on('pageerror',e=>issues.push(e.message));a.on('request',r=>{if(/^https?:/.test(r.url()))issues.push('outside request')})}
   const open=async f=>{await p.goto(pathToFileURL(path.resolve(results,f)).href);await p.evaluate(()=>document.fonts.ready)};
   const reg=fs.readFileSync(path.resolve(__dirname,"fonts/NTReportSans-Text.ttf")).toString("base64");
   const bold=fs.readFileSync(path.resolve(__dirname,"fonts/NTReportSans-Semibold.ttf")).toString("base64");
   await c.setContent(`<!doctype html><html lang="en"><meta charset="utf-8"><style>
     @font-face{font-family:NT;src:url("data:font/ttf;base64,${reg}");font-weight:400}
     @font-face{font-family:NT;src:url("data:font/ttf;base64,${bold}");font-weight:700}
     *{box-sizing:border-box}body{width:1200px;height:900px;margin:0;background:#191e2b;color:#f8f9fc;font:21px/1.48 NT,Arial,sans-serif}
     #screen{display:block;width:1200px;height:765px}#strip{height:4px;background:#386ff1}
     footer{height:131px;display:flex;align-items:center;padding:0 38px;gap:28px}
     .aside{width:213px}#id{font-size:16px;color:#abc1ff;font-weight:400;letter-spacing:.6px;font-variant-numeric:tabular-nums}#sub{display:block;font-size:22px;font-weight:bold;margin-top:5px}
     #caption{border-left:1px solid #445066;padding:2px 0 2px 28px;white-space:pre;max-width:880px}
     #ptr{position:absolute;display:none;width:24px;height:24px;border:2.6px solid #be471d;border-radius:50%;background:#ff995141;box-shadow:0 0 0 2px white}
   </style><img id="screen"><div id="strip"></div><footer><div class="aside"><div id="id"></div><span id="sub"></span></div><div id="caption"></div></footer><span id="ptr"></span></html>`);
   await c.evaluate(()=>document.fonts.ready);
   let frame=0,end=0,i=-1,srt='',lastFrame=null;
   encoder=spawn(ffmpeg||'ffmpeg',['-hide_banner','-loglevel','error','-f','image2pipe','-framerate',String(fps),'-vcodec','png','-i','pipe:0','-an','-c:v','libx264','-threads','4','-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','-metadata','title=NoticeTrace review workflow','-n',file('Video_1.mp4')],{stdio:['pipe','inherit','inherit']});
   const done=once(encoder,'close');
   const begin=()=>{assert.equal(frame,end);const [ix,d,label,s,t]=cue[++i];end+=d*fps;srt+=(i+1)+'\n'+time(frame)+' --> '+time(end)+'\n'+s+'\n'+t+'\n\n';console.log(ix,label)};
   const show=async(n=0,m=null,proof=false,same=false)=>{
     n=n||end-frame;assert(n>0&&frame+n<=end);
     const [ix,,label,s,t]=cue[i];
     if(!same||!lastFrame)lastFrame=(await p.screenshot({caret:'hide'})).toString('base64');
     const ok=await c.evaluate(async([pic,ix,label,ss,point,max])=>{
       const $=x=>document.getElementById(x),img=$('screen');$('id').textContent=ix+'   /   '+max;$('sub').textContent=label;$('caption').textContent=ss;$('strip').style.width=(Number(ix)*100/max)+'%';
       const q=$('ptr');q.style.display=point?'block':'none';if(point){q.style.left=(point.x-12)+'px';q.style.top=(point.y-12)+'px'}
       const v='data:image/png;base64,'+pic;if(img.src!==v){img.src=v;await img.decode()}
       return $('caption').scrollWidth<=$('caption').clientWidth&&$('sub').offsetHeight<50&&document.body.scrollWidth<=1200;
     },[lastFrame,ix,label,s+'\n'+t,m,cue.length]);assert(ok,'Caption overflow '+ix);
     const buf=await c.screenshot();if(proof)fs.writeFileSync(file('step'+ix+'.png'),buf);
     if(proof&&ix==='04')fs.writeFileSync(file('Video_1_still.png'),buf);
     for(let j=0;j<n;j++)if(!encoder.stdin.write(buf))await once(encoder.stdin,'drain');frame+=n;
   };
   const dot=async(a,edge='end')=>{const r=await p.locator(a).first().boundingBox(),x=edge==='end'?r.x+r.width-12:r.x+11;assert(r.y>=0&&r.y+r.height<=766,'Point not visible '+a);return{x,y:r.y+r.height/2}};
   const pick=async(sel,delay=20)=>{const m=await dot(sel);await show(delay,m);await p.locator(sel).first().click()};
   const save=async(sel,name)=>{const m=await dot(sel);await show(20,m);const event=p.waitForEvent('download');await p.click(sel);await(await event).saveAs(file(name));await show(14)};
   await open('timeline/trace.html');begin();assert.equal(await p.locator('.linkcell').count(),4);await show(0,null,true);
   begin();await pick('[data-id="0"]');assert.match(await p.innerText('#detail'),/4 days before/);await show(0,null,true);
   begin();await pick('[data-id="2"]');assert.match(await p.innerText('#chead'),/L02/);await show(0,null,true);
   begin();await pick('[data-id="3"]');assert.match(await p.innerText('#values'),/7,900/);await show(0,null,true);
   begin();await show(0,await dot('#detail .lag','start'),true);
   begin();await p.evaluate(()=>window.scrollTo(0,document.body.scrollHeight));await pick('[data-cap="5"]',22);assert.match(await p.innerText('#dateview'),/H06/);await show(0,await dot('[data-cap="5"]'),true);
   begin();await pick('[data-cap="14"]',24);assert.match(await p.innerText('#dateview'),/H15/);await show(0,await dot('[data-cap="14"]'),true);
   await p.evaluate(()=>window.scrollTo(0,0));begin();await show(14,await dot('#decision'));await p.selectOption('#decision','request');await p.click('#note');
   for(const part of ['Check ','the revised ','assumptions ','with the ','study authors.']){await p.keyboard.type(part);await show(7)}
   await show(0,null,true);
   begin();await save('#save','progress.json');await save('#export','decisions.csv');
   assert.equal(JSON.parse(fs.readFileSync(file('progress.json'))).state[3].decision,'request');assert(fs.readFileSync(file('decisions.csv'),'utf8').includes('study authors.'));await show(0,null,true);
   await open('entry.html');begin();await pick('#sample',22);await show(0,null,true);
   begin();await pick('[data-show]');const inner=p.frameLocator('#preview');await inner.locator('#matrix').waitFor();assert.equal(await inner.locator('.linkcell').count(),2);assert.match(await inner.locator('#basis').innerText(),/Local entry only/); 
   // Use the form's actual worksheet export, at the same width as the other reports.
   const ready=p.waitForEvent('download');await p.click('#download');await (await ready).saveAs(file('worksheet.html'));
   await p.goto(pathToFileURL(file('worksheet.html')).href);await p.evaluate(()=>document.fonts.ready);
   assert.equal(await p.locator('.linkcell').count(),2);assert.match(await p.innerText('#basis'),/Local entry only/);
   await show(0,await dot('.linkcell >> nth=1'),true);
   await open('replication_xml/target_checks.html');begin();assert.equal(await p.locator('.item').count(),112);
   await show(68,null,true);await pick('[data-filter="via"]',30);assert.equal(await p.locator('.item').count(),2);await show();
   begin();assert.match(await p.innerText('#id'),/R068/);await show(0,await dot('.paths a:nth-of-type(2)'),true);
   begin();await pick('.item:nth-child(2)',22);assert.match(await p.innerText('#id'),/R089/);await show(54,null,true);await save('#export','paths.csv');assert.equal(fs.readFileSync(file('paths.csv'),'utf8').trim().split(/\r?\n/).length,3);
   await show();
   await open('challenge_xml/target_checks.html');begin();await pick('[data-filter="ids"]',20);assert.match(await p.innerText('#id'),/D057/);await p.evaluate(()=>window.scrollTo(0,Math.min(176,document.body.scrollHeight-innerHeight)));await show(0,null,true);
   await open('pdf_74_joined/link_map.html');begin();assert.match(await p.innerText('#detail'),/M040/);await show(0,null,true);
   await open('pdf_334_joined/link_map.html');begin();assert.match(await p.innerText('#detail'),/R006/);await p.evaluate(()=>window.scrollTo(0,200));await show(0,null,true);
   await open('phrases/phrases.html');begin();assert.match(await p.innerText('#detail'),/Aglonucci/);await show(0,null,true);
   begin();await pick('aside button:nth-child(2)',25);assert.match(await p.innerText('#detail'),/1 nested/);await show(0,null,true);
   const locate=async(folder,needle,expected)=>{
     await open(folder+'/locate.html');
     await p.fill('#query',needle);await p.evaluate(()=>document.fonts.ready);
     assert.equal(await p.locator('#list button').count(),1);
     assert.equal(await p.locator('.choice').first().getAttribute('data-pid'),expected);
   };
   await locate('locate','S043 / 10.1111/j.1348-0421.2008.00083.x','P003');
   begin();await show(0,await dot('.choice .identity','start'),true);
   begin();await pick('#ov',18);assert.equal(await p.locator('.choice').nth(1).getAttribute('data-pid'),'P002');
   await show(0,await dot('.choice:nth-child(2) .identity','start'),true);
   await locate('primers','J001 / 10.1073/pnas.1220813110','P0007');
   begin();assert.equal(await p.locator('.choice').nth(1).getAttribute('data-pid'),'P0003');
   await show(0,await dot('.choice:nth-child(2) .identity','start'),true);
   assert.equal(i+1,cue.length);assert.equal(frame,end);assert.deepEqual(issues,[]);
   encoder.stdin.end();const [status]=await done;assert.equal(status,0);
   fs.writeFileSync(file('Video_1.srt'),srt);
   console.log('Verified',frame,'frames at',fps,'fps. No outside requests.');
 }finally{if(encoder&&encoder.exitCode===null)encoder.kill();await b.close()}
})().then(()=>process.exit(0)).catch(err=>{console.error(err);process.exit(1)});
