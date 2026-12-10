'use strict';
// La Vista no altera el estado del inventario: solo representa la traza del Modelo.
const $=id=>document.getElementById(id);
const fmt=(v,d=2)=>Number(v).toLocaleString('es-EC',{minimumFractionDigits:d,maximumFractionDigits:d});
const configPlot={responsive:true,displaylogo:false,locale:'es',modeBarButtonsToRemove:['lasso2d','select2d']};
const layoutBase={font:{family:'system-ui, Arial, sans-serif',size:13,color:'#393444'},paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',margin:{l:60,r:15,b:55,t:15}};
let data=null,serieActual=[],faseActual=1,temporizador=null,diaGraficado=-1,peticionActiva=0;
const cacheTrazas=new Map();
let escalaVista=1;
const tituloFase=['Revisión de vencimientos','Recepción de productos','Ventas por FEFO','Nuevo pedido al proveedor'];

function configurar(){
 const e=data.escenarios,b=data.mejor,c=data.chi_cuadrado;
 $('mejorCosto').textContent=fmt(b.costo_anual);$('mejorPar').textContent=`(${b.s}, ${b.S})`;
 $('mejorDemanda').textContent=fmt(b.demanda_atendida_pct)+' %';$('estadistico').textContent=fmt(c.estadistico);
 $('estadoChi').textContent=c.no_rechaza_uniformidad?'No se rechaza H₀ · límite 16,919':'Se rechaza H₀ · límite 16,919';
 const tbody=$('tabla').querySelector('tbody');
 e.forEach(f=>{
  const tr=document.createElement('tr');if(f.s===b.s)tr.className='best';
  tr.innerHTML=`<td>(${f.s}, ${f.S})</td><td>${fmt(f.costo_anual)}</td><td>${fmt(f.ic_inf)} – ${fmt(f.ic_sup)}</td><td>${fmt(f.demanda_atendida_pct)} %</td><td>${fmt(f.pedidos_anuales,1)}</td><td>${fmt(f.vencidos_anuales,1)}</td>`;
  tbody.appendChild(tr);$('escenario').add(new Option(`(${f.s}, ${f.S})`,`${f.s}-${f.S}`));
 });
 $('escenario').value=`${b.s}-${b.S}`;
 for(let anio=1;anio<=data.parametros.dias/365;anio++)$('anio').add(new Option(`Año ${anio}`,String(anio)));
 $('escenario').addEventListener('change',()=>{pausar();cargarAnio(false)});
 $('anio').addEventListener('change',()=>{pausar();cargarAnio(false)});
 $('dia').addEventListener('input',()=>{pausar();faseActual=1;renderDia(false)});
 $('anterior').addEventListener('click',()=>{pausar();cambiarDia(-1)});
 $('siguiente').addEventListener('click',()=>{pausar();cambiarDia(1)});
 $('reproducir').addEventListener('click',alternarPlay);
 $('verVencimientoReal').addEventListener('click',verVencimientoReal);
 document.querySelectorAll('#fases button[data-fase]').forEach(b=>b.addEventListener('click',()=>{pausar();faseActual=Number(b.dataset.fase);renderDia(true)}));
 ajustarVistaFija();
}
function crearGraficas2D(){
 const e=data.escenarios,labels=e.map(f=>`${f.s} / ${f.S}`);
 Plotly.newPlot('costosPlot',[{type:'bar',x:labels,y:e.map(f=>f.costo_anual),marker:{color:e.map(f=>f.s===data.mejor.s?'#7444f8':'#56c7e9'),line:{color:'#19171e',width:1}},error_y:{type:'data',symmetric:false,array:e.map(f=>f.ic_sup-f.costo_anual),arrayminus:e.map(f=>f.costo_anual-f.ic_inf),visible:true},hovertemplate:'(%{x})<br>Costo anual %{y:.2f}<extra></extra>'}],{...layoutBase,yaxis:{title:'Unidades monetarias',rangemode:'tozero',gridcolor:'#e9e6ef'},xaxis:{title:'Nivel s / objetivo S'}},configPlot);
 const campos=['costo_pedidos','costo_almacen','costo_no_atendido','costo_vencimiento'];
 const titulos=['Pedidos','Almacenamiento','No atendidos','Vencimiento'],cs=['#7444f8','#52d6b2','#ffb547','#ff6b77'];
 Plotly.newPlot('componentesPlot',campos.map((f,i)=>({type:'bar',name:titulos[i],x:labels,y:e.map(r=>r[f]),marker:{color:cs[i]},hovertemplate:`${titulos[i]}: %{y:.2f}<extra></extra>`})),{...layoutBase,barmode:'stack',yaxis:{title:'Costo anual',gridcolor:'#e9e6ef'},legend:{orientation:'h',y:-.30,x:0,font:{size:11}},margin:{l:60,r:10,b:75,t:15}},configPlot);
 const c=data.chi_cuadrado,x=c.observados.map((_,i)=>`${(i/10).toFixed(1)}–${((i+1)/10).toFixed(1)}`);
 Plotly.newPlot('chiPlot',[{type:'bar',x,y:c.observados,name:'Observada',marker:{color:'#7444f8'}},{type:'scatter',x,y:x.map(()=>1000),mode:'lines+markers',name:'Esperada',line:{color:'#ff9d35',dash:'dash',width:3},marker:{size:7}}],{...layoutBase,margin:{l:50,r:10,b:70,t:10},yaxis:{title:'Frecuencia',gridcolor:'#e9e6ef'},legend:{orientation:'h',y:-.32}},configPlot);
}
// Vista frontal FIJA: solo cambia el tamaño para adaptarse a la pantalla.
// No hay rotación, movimiento de cámara ni zoom con ratón o teclado.
function ajustarVistaFija(){
 const escena=$('escena3d');
 const ancho=escena.clientWidth;
 const alto=escena.clientHeight;
 escalaVista=Math.min(1.22,Math.max(.31,Math.min((ancho-38)/760,(alto-92)/440)));
 $('camara3d').style.transform=`translate(-50%,-50%) scale(${escalaVista})`;
}
window.addEventListener('resize',ajustarVistaFija);

async function cargarAnio(reiniciarDia=true){
 const identificador=++peticionActiva,clave=$('escenario').value,anio=Number($('anio').value),cacheClave=`${clave}/${anio}`;
 if(reiniciarDia)$('dia').value=1;
 $('reproducir').disabled=true;$('faseTitulo').textContent='Organizando estantes…';$('faseDescripcion').textContent=`Consultando año ${anio} de 10 para el escenario (${clave.replace('-', ', ')}).`;
 $('eventoFlujo').textContent='Recuperando lotes y movimientos reales…';
 try{
  if(!cacheTrazas.has(cacheClave)){
   const [s,S]=clave.split('-').map(Number);
   const respuesta=await fetch(`/api/traza?s=${s}&S=${S}&anio=${anio}`);
   if(!respuesta.ok)throw Error(`Error HTTP ${respuesta.status}`);
   const paquete=await respuesta.json();cacheTrazas.set(cacheClave,paquete.dias);
  }
  if(identificador!==peticionActiva)return;
  serieActual=cacheTrazas.get(cacheClave);
  $('dia').max=String(serieActual.length);
  $('dia').value=String(Math.min(Number($('dia').value),serieActual.length));
  faseActual=1;diaGraficado=-1;renderDia(false);
 }catch(error){
  if(identificador!==peticionActiva)return;
  $('faseTitulo').textContent='No se pudo cargar el año';$('eventoFlujo').textContent=error.message;
 }finally{if(identificador===peticionActiva)$('reproducir').disabled=false}
}
function cambiarDia(paso){
 if(!serieActual.length)return;
 const control=$('dia');control.value=Math.max(1,Math.min(serieActual.length,Number(control.value)+paso));faseActual=1;renderDia(false);
}
function pausar(){if(temporizador){clearInterval(temporizador);temporizador=null}$('reproducir').textContent='▶ Reproducir'}
function alternarPlay(){
 if(!serieActual.length)return;
 if(temporizador){pausar();return}
 $('reproducir').textContent='Ⅱ Pausar';
 temporizador=setInterval(()=>{
  if(faseActual===3){if(Number($('dia').value)>=serieActual.length){pausar();return}$('dia').value=Number($('dia').value)+1;faseActual=0}
  else faseActual+=1;
  renderDia(true);
 },1150);
}
function prepararEstanterias(){
 const estructura=$('rackEstructura');
 for(let i=0;i<9;i++){
  const modulo=document.createElement('div');modulo.className='rack-modulo';
  modulo.style.left=(7+(i%3)*127)+'px';modulo.style.top=(9+Math.floor(i/3)*107)+'px';
  const tablero=document.createElement('div');tablero.className='rack-tablero';
  modulo.appendChild(tablero);estructura.appendChild(modulo);
 }
}
function caja(izq,arr,z,paleta){
 const c=document.createElement('div');c.className='caja3d';
 c.style.left=izq+'px';c.style.top=arr+'px';c.style.setProperty('--pila',`${Math.round(z/30)*2}px`);
 c.style.setProperty('--cara',paleta[0]);c.style.setProperty('--arriba',paleta[1]);c.style.setProperty('--lado',paleta[2]);
 c.innerHTML='<span class="tapa"></span><span class="frente"></span><span class="costado"></span>';
 return c;
}
function poblarEstantes(fase,dia,evento){
 const tabla=$('estantes3d');tabla.replaceChildren();
 const colores=[['#42c8af','#b1f8e6','#198771'],['#ffbb44','#ffeb9d','#d27c20'],['#579cf4','#b9ddff','#3365c2'],['#be8bfa','#ead0ff','#7c51ba'],['#fc7f8f','#ffd2da','#b83d56'],['#79d5a0','#d8ffd9','#379566']];
 const lotes=fase.lotes||[],idsFEFO=new Set((evento.despachados||[]).map(l=>l.id));
 lotes.slice(0,9).forEach((lote,j)=>{
  const estante=document.createElement('div');estante.className='estante-bahia';
  estante.style.left=(7+(j%3)*127)+'px';estante.style.top=(9+Math.floor(j/3)*107)+'px';
  if(idsFEFO.has(lote.id)&&faseActual===2)estante.classList.add('prioridad');
  const paleta=colores[j%colores.length],cajas=Math.min(6,Math.max(1,Math.ceil(lote.cantidad/15)));
  for(let k=0;k<cajas;k++){
   const x=5+(k%3)*32,y=30+Math.floor(k/3)*32,z=0;
   estante.appendChild(caja(x,y,z,paleta));
  }
  const etiqueta=document.createElement('span');etiqueta.className='etiqueta-lote';etiqueta.textContent=`Lote ${lote.id} · ${lote.cantidad} u.`;
  const vencimiento=document.createElement('span');vencimiento.className='bahia-nombre';vencimiento.textContent=`Vence: ${lote.vence}`;
  estante.append(etiqueta,vencimiento);tabla.appendChild(estante);
 });
 const lista=$('listaLotes');lista.replaceChildren();
 lotes.forEach((lote,j)=>{
  const card=document.createElement('div');card.className='lote-dato'+(j===0?' preferido':'');
  const icon=document.createElement('span');icon.className='lote-icono';icon.textContent='📦';
  const texto=document.createElement('span');
  const titulo=document.createElement('strong');titulo.textContent=`Lote ${lote.id}${j===0?' · próximo FEFO':''}`;
  const detalle=document.createElement('small');detalle.textContent=`Recibido ${lote.recibido} · vence ${lote.vence}`;
  const cantidad=document.createElement('b');cantidad.textContent=String(lote.cantidad);
  texto.append(titulo,detalle);card.append(icon,texto,cantidad);lista.appendChild(card);
 });
 if(!lotes.length)lista.textContent='No quedan unidades en estantes.';
 $('existenciasFase').textContent=fase.inventario;
 $('pendientesFase').textContent=fase.pendientes.reduce((sum,p)=>sum+p.cantidad,0);
}
function animacion(evento){
 const movil=$('paqueteViaje');movil.hidden=true;movil.classList.remove('animar');
 const rutas=[['560px','100px','661px','92px',evento.vencidos,'✕'],['103px','234px','240px','233px',evento.recibidos,'📦'],['510px','250px','657px','264px',evento.atendidos,'📦'],['350px','270px','101px','248px',evento.pedidos,'↗']];
 const [x1,y1,x2,y2,n,em]=rutas[faseActual];if(!n)return;
 movil.style.setProperty('--desde-x',x1);movil.style.setProperty('--desde-y',y1);
 movil.style.setProperty('--hasta-x',x2);movil.style.setProperty('--hasta-y',y2);
 $('paqueteValor').textContent=em;movil.hidden=false;void movil.offsetWidth;movil.classList.add('animar');
}
async function verVencimientoReal(){
 // En el escenario (900, 950) el lote inicial vence al comenzar el día 61.
 // Este evento procede de la simulación real, no de una ilustración inventada.
 pausar();
 $('escenario').value='900-950';
 $('anio').value='1';
 await cargarAnio(false);
 if(!serieActual.length)return;
 const posicion=serieActual.findIndex(d=>d.vencidos>0);
 if(posicion<0)return;
 $('dia').value=String(posicion+1);
 faseActual=0;
 renderDia(true);
 document.getElementById('escena3d').scrollIntoView({behavior:'smooth',block:'center'});
}
function mostrarFase(d,animar){
 const estado=d.estado_fases[faseActual];$('faseTitulo').textContent=tituloFase[faseActual];
 $('escena3d').dataset.fase=String(faseActual);
 const textos=[
  d.vencidos?`${d.vencidos} unidades caducadas retiradas.`:'Sin productos caducados en este día.',
  d.recibidos?`Ingresaron ${d.recibidos} unidades al almacén.`:'Hoy no llegaron pedidos.',
  `${d.atendidos} unidades entregadas de ${d.demanda} solicitadas.`,
  d.pedidos?`Se pidieron ${d.pedidos} unidades; entrega en ${d.plazo_pedido} día(s).`:'Hoy no fue necesario pedir.'
 ];
 $('faseDescripcion').textContent=textos[faseActual];
 const eventos=[d.vencidos?`Se retiraron ${d.retirados.map(l=>`L${l.id} (${l.cantidad})`).join(', ')}`:'0 caducados',
 d.recibidos?`Nuevos lotes: ${d.recibidos_lotes.map(l=>`L${l.id} (${l.cantidad})`).join(', ')}`:'Recepción vacía',
 d.no_atendidos?`${d.no_atendidos} unidades sin atender`:'Demanda atendida',
 d.pedidos?`Pedido pendiente: ${d.pedidos} unidades`:'No se generó pedido'];
 $('eventoFlujo').textContent=eventos[faseActual];
 $('vencidosEnZona').textContent=`${d.vencidos} u.`;
 document.querySelectorAll('#fases [data-fase]').forEach((b,i)=>{b.classList.toggle('activo',i===faseActual);b.setAttribute('aria-pressed',String(i===faseActual))});
 poblarEstantes(estado,d.dia,d);
 if(animar)animacion(d);else{$('paqueteViaje').hidden=true;$('paqueteViaje').classList.remove('animar')}
}
function serie2d(serie,dia){
 if(dia===diaGraficado)return;diaGraficado=dia;
 const seleccionado=serie.find(x=>x.dia===dia);
 if(!seleccionado)return;
 Plotly.react('seriePlot',[
  {type:'scatter',mode:'lines',x:serie.map(x=>x.dia),y:serie.map(x=>x.inventario),fill:'tozeroy',fillcolor:'rgba(116,68,248,.10)',line:{color:'#7444f8',width:2.5},name:'Existencias'},
  {type:'scatter',x:[dia],y:[seleccionado.inventario],mode:'markers',marker:{size:13,color:'#ffb347',line:{width:2,color:'#18171f'}},name:'Día elegido'}],
  {...layoutBase,margin:{l:60,r:12,t:16,b:43},xaxis:{title:'Día global',range:[serie[0].dia,serie[serie.length-1].dia]},yaxis:{title:'Inventario final',rangemode:'tozero',gridcolor:'#e9e6ef'},showlegend:false,shapes:[{type:'line',x0:dia,x1:dia,yref:'paper',y0:0,y1:1,line:{color:'#ff993f',dash:'dot'}}]},configPlot);
}
function renderDia(animar=false){
 if(!serieActual.length)return;
 const posicion=Number($('dia').value)-1,d=serieActual[posicion],anio=Number($('anio').value);
 $('diaTitulo').textContent=`Día ${posicion+1}`;
 $('rangoTitulo').textContent=`Año ${anio} · día ${posicion+1} de 365`;
 $('fechaEstado').textContent=`Día global ${d.dia} de ${data.parametros.dias.toLocaleString('es-EC')}`;
 $('serieTitulo').textContent=`Existencias del año ${anio} · 2D`;
 mostrarFase(d,animar);
 const indicadores=[['📦 Inventario',d.inventario],['🛍 Demanda',d.demanda],['✓ Atendidos',d.atendidos],['✕ No atendidos',d.no_atendidos],['🚚 Recibidos',d.recibidos],['↗ Pedido',d.pedidos],['✕ Vencidos',d.vencidos]];
 $('dayTiles').innerHTML=indicadores.map(([nombre,valor])=>`<div class="day-tile"><small>${nombre}</small><strong>${valor}</strong></div>`).join('');
 serie2d(serieActual,d.dia);
}
fetch('/api/resultados').then(r=>{if(!r.ok)throw Error('Resultados no encontrados');return r.json()}).then(r=>{data=r;configurar();crearGraficas2D();cargarAnio(true)}).catch(err=>{
 $('faseTitulo').textContent='No se pudo abrir la simulación';$('faseDescripcion').textContent=`${err.message}. Ejecuta python3 main.py --simular.`;
});
