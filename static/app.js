'use strict';
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const catalog = JSON.parse($('#catalog').textContent);
const page = document.body.dataset.page;
const fmt = n => n.toLocaleString('vi-VN');
const money = n => fmt(n) + ' đ';
const el = (tag, cls='', text='') => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.textContent = text;
  return node;
};
function icon(name) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS(node.namespaceURI, 'use');
  use.setAttribute('href', '/static/icons.svg#' + name);
  node.classList.add('icon');
  node.append(use);
  return node;
}
async function api(path, body, method='POST') {
  const res = await fetch('/api/'+path, body === undefined ? {} : {
    method, headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
  });
  if (!res.headers.get('content-type')?.includes('application/json'))
    throw new Error('Không nhận được dữ liệu. Vui lòng thử lại.');
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Có lỗi khi xử lý yêu cầu.');
  return data;
}
let timer;
function notice(error) {
  const node = $('#notice');
  node.hidden = false;
  node.textContent = error.message;
  clearTimeout(timer);
  timer = setTimeout(() => node.hidden=true, 5500);
}
function criteria(c) {
  const p = c.price;
  let price;
  if (p?.min && p.max) price = fmt(p.min)+' – '+money(p.max);
  else if (p?.min) price = 'Từ '+money(p.min);
  else if (p?.max) price = (p.exclusive ? 'Dưới ' : 'Tối đa ')+money(p.max);
  return [catalog.areas[c.area], price, c.amenities?.map(k=>catalog.amenities[k]).join(', ')];
}
function showCriteria(c) {
  const labels = criteria(c);
  ['area','price','amenities'].forEach((key,i) => {
    $('#'+key).textContent = labels[i] || 'Chưa chọn';
    $('#'+key).classList.toggle('chosen',!!labels[i]);
  });
  const summary = $('.mobile-summary');
  if (summary) {
    summary.textContent = labels.filter(Boolean).join(' · ');
    summary.hidden = !summary.textContent;
  }
}
function drawer(open) {
  $('aside').classList.toggle('open',open);
  $('.shade').hidden = !open;
}
$('.menu').onclick = () => drawer(true);
$('.shade').onclick = () => drawer(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape') drawer(false)});
$('.new').onclick = async () => {
  try {
    await api('reset',{});
    location.assign('/');
  } catch(e) { notice(e); }
};
function statusBadge(room) {
  return el('span',room.available?'badge':'badge off',room.available?'Còn trống':'Đã thuê');
}
function roomCard(r) {
  const card = el('article','room');
  const heading = el('div','row');
  heading.append(el('b','',r.code+' · '+r.location),statusBadge(r));
  const price = el('div','rent',money(r.price));
  price.append(el('small','',' / tháng  ·  '+fmt(r.size)+' m²'));
  const chips = el('div','chips');
  r.labels.forEach(label=>chips.append(el('span','chip',label)));
  card.append(heading,price,chips);
  return card;
}
let model = 'CRF';
function selectModel(name) {
  model = name;
  $$('[data-model]').forEach(b=>b.setAttribute('aria-pressed', b.dataset.model===model));
}
function showTurn(turn) {
  const messages = $('.messages');
  $('.welcome').hidden = true;
  messages.hidden = false;
  const question = el('div','user',turn.text);
  const answer = el('div','assistant');
  const avatar = el('img');
  avatar.src='/static/logo.svg';
  avatar.alt='TrọMây';
  const body = el('div','answer');
  body.append(el('small','source',[turn.model,turn.source].filter(Boolean).join(' · ')),
              el('div','reply',turn.reply || 'Đang trả lời…'));
  if (!turn.reply) body.classList.add('loading');
  if (turn.rooms?.length) {
    const list = el('div','room-grid');
    turn.rooms.forEach(room=>list.append(roomCard(room)));
    body.append(list);
  }
  answer.append(avatar,body);
  messages.append(question,answer);
  return {question,answer};
}
function busy(active) {
  $$('#composer button,.new,[data-prompt],[data-model]').forEach(button=>button.disabled=active);
  $('#composer').setAttribute('aria-busy',active);
}
async function send(text) {
  if (!text || $('#composer button').disabled) return;
  const input = $('textarea');
  input.value='';
  input.style.height='';
  busy(true);
  const pending = showTurn({text,model});
  $('.thread').scrollTop = $('.thread').scrollHeight;
  try {
    const result = await api('chat',{text,model});
    pending.question.remove();
    pending.answer.remove();
    const turn = showTurn(result);
    showCriteria(result.criteria);
    turn.question.scrollIntoView({block:'start',behavior:'smooth'});
  } catch(e) {
    pending.answer.querySelector('.reply').textContent=e.message;
    pending.answer.querySelector('.answer').classList.remove('loading');
    if(!input.value) input.value=text;
  } finally {
    busy(false);
    if (innerWidth>760) input.focus();
  }
}
function setupChat(state) {
  selectModel(state.model);
  state.turns.forEach(showTurn);
  $('.thread').scrollTop = $('.thread').scrollHeight;
  $$('[data-model]').forEach(b=>b.onclick=()=>selectModel(b.dataset.model));
  $$('[data-prompt]').forEach(b=>b.onclick=()=>send(b.dataset.prompt));
  const input = $('textarea');
  $('#composer').onsubmit=e=>{
    e.preventDefault();
    send(input.value.trim());
  };
  input.onkeydown=e=>{
    if(e.key==='Enter' && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      $('#composer').requestSubmit();
    }
  };
  input.oninput=()=>{
    input.style.height='auto';
    input.style.height=input.scrollHeight+'px';
  };
}
let rooms=[];
const fold = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replaceAll('đ','d');
function renderRooms() {
  const q = fold($('#search').value.trim());
  const status = $('#status').value;
  const filtered = rooms.filter(r=>fold(r.code+' '+r.location).includes(q) &&
    (!status || status===String(r.available)));
  $('#count').textContent = filtered.length+' phòng';
  $('#no-rooms').hidden = filtered.length>0;
  $('tbody').replaceChildren();
  for (const r of filtered) {
    const tr = el('tr');
    for(const value of [r.code,r.location,money(r.price),fmt(r.size)+' m²',r.labels.join(', ')||'—'])
      tr.append(el('td','',value));
    const status = el('td'), action=el('td'), edit=el('button','bare');
    edit.append(icon('edit'));
    edit.setAttribute('aria-label','Sửa '+r.code);
    edit.onclick=()=>openEditor(r);
    status.append(statusBadge(r));
    action.append(edit);
    tr.append(status,action);
    $('tbody').append(tr);
  }
}
function openEditor(r) {
  const form = $('#editor');
  form.reset();
  $('.error').textContent='';
  $('#editor h2').textContent = r?'Sửa phòng '+r.code:'Thêm phòng';
  form.elements.code.readOnly=!!r;
  if (r) {
    for(const k of ['code','area','size','price']) form.elements[k].value=r[k];
    form.elements.available.checked=r.available;
    $$('[name=amenities]').forEach(box=>box.checked=r.amenities.includes(box.value));
  }
  form.onsubmit=async e=>{
    e.preventDefault();
    const data=new FormData(form);
    const payload={code:data.get('code').toUpperCase(),area:data.get('area'),
      size:Number(data.get('size')),price:Number(data.get('price')),
      available:data.has('available'),amenities:data.getAll('amenities')};
    const button = $('#editor .primary');
    button.disabled=true;
    try {
      await api('rooms'+(r?'/'+r.code:''),payload,r?'PUT':'POST');
      $('dialog').close();
      await refreshRooms().catch(notice);
    } catch(e) { $('.error').textContent=e.message; }
    finally { button.disabled=false; }
  };
  $('dialog').showModal();
}
async function refreshRooms() {
  rooms=await api('rooms');
  renderRooms();
}
function spans(items) {
  const chips=el('div','chips');
  if(!items.length) chips.textContent='Không có cụm';
  items.forEach(s=>{
    const chip=el('span','chip '+s.type,s.text);
    chip.title=s.type+' ['+s.start+', '+s.end+')';
    chips.append(chip);
  });
  return chips;
}
async function compare() {
  const data=await api('compare',{text:$('#trial input').value});
  $('#output').replaceChildren();
  for(const [name,res] of Object.entries(data)) {
    const panel=el('div','panel sample');
    panel.append(el('h3','',name),spans(res.spans));
    const labels=criteria(res.criteria);
    ['Khu vực','Ngân sách','Tiện ích'].forEach((label,i)=>{
      const row=el('div','row');
      row.append(el('span','',label),el('b','',labels[i]||'—'));
      panel.append(row);
    });
    $('#output').append(panel);
  }
}
const percent = n => (n*100).toFixed(2).replace('.',',')+'%';
function report(data) {
  const box=$('#report');
  if(!data) {
    box.append(el('p','panel sample','Chưa có báo cáo cho mô hình này. Chạy python experiment.py evaluate để đánh giá.'));
    return;
  }
  const counts=data.split.counts;
  box.append(el('p','muted',counts.train+' câu huấn luyện · '+counts.validation+' xác thực · '+
     counts.test+' kiểm thử · '+data.backend));
  const table=el('table','panel metrics');
  const rows=[
    ['Chỉ số','CRF','HMM'],
    ['Precision',r=>percent(r.micro.precision)],['Recall',r=>percent(r.micro.recall)],
    ['Micro-F1',r=>percent(r.micro.f1)],
    ...['LOCATION','PRICE','AMENITY'].map(k=>['F1 · '+k,r=>percent(r.per_type[k].f1)]),
    ['Câu đúng toàn bộ',r=>percent(r.exact)],
    ['Trung vị (ms/câu)',r=>fmt(Number(r.median_ms.toFixed(3)))],
    ['Tìm đúng phòng',r=>percent(r.rooms.accuracy)+' ('+r.rooms.correct+'/'+r.rooms.total+')']
  ];
  rows.forEach(([label,value],i)=>{
    const tr=el('tr');
    tr.append(el(i?'td':'th','',label));
    for (const k of ['CRF','HMM']) tr.append(el(i?'td':'th','',i?value(data.results[k]):k));
    table.append(tr);
  });
  const wrap=el('div','table-wrap panel');
  wrap.append(table);
  box.append(wrap,el('h2','','Ví dụ gán nhãn sai'));
  const pair=el('div','pair');
  for(const [name,r] of Object.entries(data.results)) {
    const panel=el('div','panel sample');
    panel.append(el('h3','',name));
    if(!r.errors.length) panel.append(el('p','','Không có câu sai.'));
    r.errors.forEach((item,i)=>{
      const d=el('details');
      d.open=i===0;
      d.append(el('summary','',item.text),el('small','','Nhãn chuẩn'),spans(item.gold),
        el('small','','Dự đoán'),spans(item.predicted));
      panel.append(d);
    });
    pair.append(panel);
  }
  box.append(pair);
}
async function init() {
  const state=await api('session');
  showCriteria(state.criteria);
  if(page==='/') setupChat(state);
  if(page==='/rooms') {
    $('.add').onclick=()=>openEditor();
    $('.cancel').onclick=()=>$('dialog').close();
    $('#search').oninput=renderRooms;
    $('#status').onchange=renderRooms;
    await refreshRooms();
  }
  if(page==='/compare') {
    $('#trial').onsubmit=e=>{e.preventDefault();compare().catch(notice)};
    await Promise.all([compare(),api('report').then(report)]);
  }
}
init().catch(notice);
