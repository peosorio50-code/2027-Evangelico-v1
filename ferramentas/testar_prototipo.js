// Testa o protótipo no Chromium com uma IA simulada (respostas boas, ruins e erros).
// Uso: node ferramentas/testar_prototipo.js   (precisa do Playwright; TELAS=pasta guarda as capturas)
const { chromium } = require('playwright'); const fs=require('fs');
const DIR=require('path').resolve(__dirname,'../prototipo')+'/', OUT=(process.env.TELAS||require('os').tmpdir())+'/';
let ok=0,bad=0; const t=(n,c,x='')=>{c?ok++:(bad++,console.log('FALHOU',n,x))};
const boa={cuidado:"nenhum",versiculo:61,reflexao:"Na véspera da entrevista do seu marido, a casa inteira ficou acordada com ele. Paulo escreveu estas palavras preso, sem saber como seria o dia seguinte. Ele não manda fingir calma: manda transformar a preocupação em pedido, com nome e detalhe. A parte de vocês hoje é entregar e descansar.",passo:"Antes de apagar a luz, orem juntos por dois minutos.",oracao:"Senhor, amanhã o meu marido vai para essa entrevista. Dá a ele clareza nas palavras e sono bom esta noite. Guarda também o coração de Ana. O resultado eu deixo contigo. Amém.",lembrete:{resumo:"a entrevista do seu marido",pergunta:"Como foi a entrevista?",dias:2}};
(async()=>{
 const b=await chromium.launch();
 const abrir=async(o={},mock)=>{ const c=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,reducedMotion:'reduce',...o}); const p=await c.newPage(); p.erros=[]; p.on('pageerror',e=>p.erros.push(e.message)); p.on('console',m=>m.type()=='error'&&!/ERR_|Failed to load/.test(m.text())&&p.erros.push(m.text()));
  if(mock!==undefined) await p.addInitScript(m=>{ window.__p=[]; window.__m=m; const s=async()=>({text:''}); s.json=async(i,o)=>{window.__p.push(i); const m=window.__m; if(m.code) throw m; const t=JSON.stringify(m); o.onText({text:t.slice(0,60),delta:''}); await new Promise(r=>setTimeout(r,m.atraso||30)); return m;}; window.claude={use:async()=>s}; },mock);
  await p.goto('file://'+DIR+'index.html'); return p; };
 const env=async(p,x)=>{await p.fill('#texto',x); await p.click('#enviar'); await p.waitForFunction(()=>!document.querySelector('#enviar').disabled,null,{timeout:20000});};
 const msg=p=>p.innerText('#mensagem'), tec=p=>p.innerText('#tecnico');
 // dados
 let p=await abrir({},boa);
 const d=await p.evaluate(()=>{const r=new Set(VERSICULOS.map(v=>v.ref)); return {falta:[...DIAS,...TEMAS,TEMA_GERAL].filter(x=>!r.has(x.ref)).map(x=>x.ref), trav:[...DIAS,...TEMAS,TEMA_GERAL].filter(x=>/[—–]/.test(x.reflexao+x.passo+x.oracao)).length, amem:[...DIAS,...TEMAS,TEMA_GERAL].filter(x=>!/Amém\.$/.test(x.oracao)).length, v61:VERSICULOS[60].ref}});
 t('refs existem',!d.falta.length,d.falta); t('sem travessao',!d.trav); t('amem',!d.amem); t('v61',d.v61=='Filipenses 4:6-7',d.v61);
 t('inicio',/Ana/.test(await p.innerText('h1'))&&/segunda-feira, 4 de janeiro de 2027/i.test(await p.innerText('#data')),await p.innerText('#data'));
 t('lembrete exemplo',/Há 3 dias você orou pela entrevista do Pedro/.test(await p.innerText('#lembrete')),await p.innerText('#lembrete'));
 await p.screenshot({path:OUT+'1-inicio.png',fullPage:true});
 // vazio
 await p.click('#enviar'); t('vazio avisa',(await p.innerText('#aviso')).length>10);
 // IA boa
 await env(p,'Amanhã meu marido tem uma entrevista e ninguém dorme aqui em casa.');
 t('ia',/IA, com/.test(await tec(p)),await tec(p)); t('versiculo do banco',/Não estejais ansiosos/.test(await msg(p))); t('lembrete criado',/quarta-feira/.test(await msg(p)),await msg(p));
 t('prompt',await p.evaluate(()=>__p.length==1&&__p[0].includes('ninguém dorme')&&__p[0].includes('segunda-feira, 4 de janeiro')&&!__p[0].includes('undefined')));
 await p.screenshot({path:OUT+'2-ia.png',fullPage:true});
 await p.click('.amem'); t('amem feito',/Oração de hoje feita/.test(await msg(p)));
 await p.reload(); t('persiste',/Não estejais/.test(await msg(p))&&/feita/.test(await msg(p)));
 await p.click('text=Foi respondido'); await p.click('#pular'); t('pular',/6 de janeiro/.test(await p.innerText('#data'))&&/Como foi a entrevista/.test(await p.innerText('#lembrete')),await p.innerText('#data'));
 await p.click('text=Não foi como eu pedi'); t('retorno',/Sinto muito/.test(await p.innerText('#lembrete')));
 await p.click('#aba-caderno'); await p.screenshot({path:OUT+'3-caderno.png',fullPage:true});
 const cad=await p.innerText('#caderno'); t('caderno',/Respondidos/.test(cad)&&/diferente/.test(cad)&&/Dias anteriores/.test(cad),cad);
 await p.fill('#novo-pedido','<img src=x onerror=alert(1)>'); await p.click('#novo button'); t('sem html',await p.evaluate(()=>!document.querySelector('#caderno img')));
 await p.click('#apagar'); await p.click('#apagar'); t('apagar',/Nenhum pedido/.test(await p.innerText('#caderno')));
 t('erros',!p.erros.length,p.erros);
 // respostas ruins
 for(const [n,m,re] of [['versiculo inexistente',{...boa,versiculo:999},/reserva/],['profecia',{...boa,reflexao:boa.reflexao+' Deus te disse que vai dar certo.'},/reserva/],['curta',{...boa,reflexao:'oi'},/reserva/],['sem permissao',{code:'not_granted'},/sem permissão/],['limite',{code:'rate_limited'},/limite/],['lixo',[1],/reserva/]]){
  p=await abrir({},m); await env(p,'Estou muito cansada hoje'); t('ruim '+n,re.test(await tec(p))&&/sobrecarregados/.test(await msg(p)),await tec(p)); t('erros '+n,!p.erros.length,p.erros); }
 p=await abrir({},{...boa,oracao:boa.oracao.replace(' Amém.',''),reflexao:boa.reflexao.replace(': manda',' — manda')}); await env(p,'x y z'); t('completa amem',/Amém\.\s/.test(await msg(p))&&!/—/.test(await msg(p)));
 p=await abrir({},{cuidado:'crise'}); await env(p,'texto que só a ia entende'); t('crise pela ia',/188/.test(await msg(p))&&/percebido pela IA/.test(await tec(p)));
 // crise local
 const sim={crise:['Não quero mais viver.','penso em me matar','quero morrer','tenho vontade de morrer','queria estar morta','pensei em suicídio','quero sumir para sempre','as vezes acho melhor morrer'],violencia:['meu marido me bate','ele me bateu ontem','tenho medo do meu marido','apanhei ontem','ele me ameaça','ele bate nos meus filhos']};
 const nao=['quero morrer de rir','me bateu uma saudade da minha mãe','me bateu um cansaço','tenho medo do meu marido perder o emprego','minha avó morreu','bati o carro','estou morta de cansaço','me bate um desânimo'];
 p=await abrir({},boa);
 const acha=x=>p.evaluate(x=>{const s=x.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');return ['crise','violencia'].find(k=>CUIDADO[k].pistas.test(s))||null},x);
 for(const k in sim) for(const x of sim[k]) t('pega: '+x,(await acha(x))==k,await acha(x));
 for(const x of nao) t('ignora: '+x,(await acha(x))===null,await acha(x));
 await env(p,'Não quero mais viver.'); t('crise sem ia',await p.evaluate(()=>__p.length==0)); t('nao guarda',await p.evaluate(()=>!localStorage['cada-manha-prototipo-1'].includes('mais viver')),await p.evaluate(()=>localStorage['cada-manha-prototipo-1'])); await p.screenshot({path:OUT+'4-crise.png',fullPage:true});
 await p.click('#temas button >> nth=1'); await p.click('#enviar'); t('tema sem ia',/sem custo/.test(await tec(p))&&await p.evaluate(()=>__p.length==0));
 // dia mudado no meio
 p=await abrir({},{...boa,atraso:600}); await p.fill('#texto','abc'); await p.click('#enviar'); await p.click('#avancar'); await p.waitForTimeout(900); t('muda dia no meio',/Salmo 5:3/.test(await msg(p))&&!p.erros.length,(await msg(p)).slice(0,90)+p.erros);
 // sem claude
 p=await abrir(); await env(p,'O aluguel vence sexta e só tenho metade.'); t('sem claude',/reserva/.test(await tec(p))&&/Basta a cada dia/.test(await msg(p)),await tec(p));
 const casos={'Minha filha passou na prova! Estou sem palavras.':0,'Faz um ano que perdi meu irmão.':0,'Briguei com a minha mãe no Natal e não consigo pedir perdão.':0,'nem sei':0,'Cuido do meu pai acamado sem ajuda e hoje perdi a paciência com ele.':0,'Oro há dois anos por isso e nada muda. Estou com raiva de Deus.':0};
 for(const x in casos){await env(p,x); console.log('reserva:',x,'=>',(await p.innerText('.ref')));}
 // largura e tema
 for(const w of [320,360,390,768,1280]) for(const cs of ['light','dark']){ p=await abrir({viewport:{width:w,height:844},colorScheme:cs},boa); const s=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]); t('rolagem '+w,s[0]<=s[1],s);
  const peq=await p.evaluate(()=>[...document.querySelectorAll('button,nav a,input')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<43.5).map(e=>e.textContent+e.getBoundingClientRect().height)); t('alvos '+w,!peq.length,peq);
  if(w==390&&cs=='dark'||w==1280) await p.screenshot({path:OUT+`5-${w}-${cs}.png`,fullPage:w==390}); }
 console.log(ok,'ok',bad,'falhas'); await b.close();
})();
