const state={catalog:null,products:[],filtered:[],category:'All',query:'',sort:'featured',visible:12,activeProduct:null};
const $=selector=>document.querySelector(selector);
const els={grid:$('#productGrid'),count:$('#resultCount'),chips:$('#categoryChips'),search:$('#searchInput'),sort:$('#sortSelect'),load:$('#loadMore'),empty:$('#emptyState'),clear:$('#clearFilters'),dialog:$('#productDialog'),dialogContent:$('#productDialogContent')};
const WHATSAPP_NUMBER='919839020190';
const PHONE_NUMBER='+919839020190';
const categories=['All','Screws & Fasteners','Prosthesis','Plates & Fixation','Nails, Pins & Wires','Fixators & Accessories','Instrument Sets'];

const escapeHtml=value=>String(value??'').replace(/[&<>'\"]/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','\"':'&quot;'}[char]));
const variantLabel=variant=>[variant.code,variant.particular,variant.size].filter(Boolean).join(' · ');
const whatsappUrl=(product,variant)=>{
  const message='Hello XL Orthopaedics, I would like to seek more information or ask a query regarding your orthopaedic implants and instruments. Please assist me.';
  return `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`;
};
const emailUrl=(product,variant)=>{
  const details=variant?`\nSelected configuration: ${variantLabel(variant)}`:'';
  const subject=encodeURIComponent(`Product enquiry: ${product.title}`);
  const body=encodeURIComponent(`Hello XL Orthopaedics,\n\nI want more information about:\n${product.title}${details}\n\nPlease share availability and further details.`);
  return `mailto:${state.catalog.contactEmail}?subject=${subject}&body=${body}`;
};

function renderChips(){
  els.chips.innerHTML=categories.map(category=>`<button class="chip ${state.category===category?'active':''}" data-category="${escapeHtml(category)}">${escapeHtml(category)}</button>`).join('');
  els.chips.querySelectorAll('.chip').forEach(button=>button.addEventListener('click',()=>{state.category=button.dataset.category;state.visible=12;applyFilters()}));
}

function searchable(product){return [product.title,product.category,product.summary,...(product.specs||[]),...(product.variants||[]).flatMap(v=>[v.code,v.particular,v.size]),product.searchKeywords||''].join(' ').toLowerCase()}

function applyFilters(){
  const query=state.query.trim().toLowerCase();
  state.filtered=state.products.filter(product=>(state.category==='All'||product.category===state.category)&&(!query||searchable(product).includes(query)));
  if(state.sort==='az')state.filtered.sort((a,b)=>a.title.localeCompare(b.title));
  if(state.sort==='category')state.filtered.sort((a,b)=>a.category.localeCompare(b.category)||a.title.localeCompare(b.title));
  renderChips();renderProducts();els.clear.hidden=state.category==='All'&&!query;
}

function productCard(product){
  const meta=product.type==='implant'?`${product.variants.length} configuration${product.variants.length===1?'':'s'}`:'Labelled instrument sheet';
  const quickVariant=product.variants[0]||null;
  return `<article class="product-card"><div class="product-image" data-open="${product.id}" tabindex="0" role="button" aria-label="View ${escapeHtml(product.title)}"><span class="type-pill">${product.type}</span><img src="${product.image}" alt="${escapeHtml(product.title)}" loading="lazy"></div><div class="product-content"><span class="product-category">${escapeHtml(product.category)}</span><h3>${escapeHtml(product.title)}</h3><p class="product-summary">${escapeHtml(product.summary)}</p><div class="product-meta"><span>${escapeHtml(meta)}</span><span>View details</span></div><div class="card-actions"><button class="button button-secondary" data-open="${product.id}">Details</button><a class="button button-primary" href="${whatsappUrl(product,quickVariant)}" target="_blank" rel="noopener">WhatsApp</a></div></div></article>`;
}

function renderProducts(){
  const shown=state.filtered.slice(0,state.visible);els.grid.innerHTML=shown.map(productCard).join('');
  els.count.textContent=`${state.filtered.length} product sheet${state.filtered.length===1?'':'s'} found`;els.empty.hidden=state.filtered.length!==0;els.load.hidden=state.visible>=state.filtered.length;
  els.grid.querySelectorAll('[data-open]').forEach(element=>{element.addEventListener('click',()=>openProduct(element.dataset.open));element.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();openProduct(element.dataset.open)}})});
}

function updateContactLinks(product){
  const select=$('#detailVariant');const variant=product.variants[Number(select?.value||0)]||null;
  $('#detailWhatsApp').href=whatsappUrl(product,variant);$('#detailEmail').href=emailUrl(product,variant);
}

function openProduct(id){
  const product=state.products.find(item=>item.id===id);if(!product)return;state.activeProduct=product;
  const specs=(product.specs||[]).length?`<ul class="spec-list">${product.specs.map(spec=>`<li>${escapeHtml(spec)}</li>`).join('')}</ul>`:'';
  const rows=product.variants||[];
  const table=rows.length?`<div class="variant-table"><div class="variant-row header"><span>Item code</span><span>Particular</span><span>Size</span></div>${rows.map(v=>`<div class="variant-row"><span>${escapeHtml(v.code)}</span><span>${escapeHtml(v.particular)}</span><span>${escapeHtml(v.size)}</span></div>`).join('')}</div>`:'';
  const options=rows.map((variant,index)=>`<option value="${index}">${escapeHtml(variantLabel(variant))}</option>`).join('');
  els.dialogContent.innerHTML=`<div class="detail-layout"><div class="detail-image"><img src="${product.image}" alt="${escapeHtml(product.title)}"></div><div class="detail-copy"><span class="product-category">${escapeHtml(product.category)}</span><h2>${escapeHtml(product.title)}</h2><p>${escapeHtml(product.summary)}</p>${specs}${table}<label class="variant-picker">${product.type==='implant'?'Select configuration':'Catalogue selection'}<select id="detailVariant">${options}</select></label><div class="detail-actions contact-detail-actions"><a class="button button-primary" id="detailWhatsApp" target="_blank" rel="noopener">WhatsApp</a><a class="button button-secondary" id="detailEmail">Email</a><a class="button button-ghost" href="tel:${PHONE_NUMBER}">Call</a></div></div></div>`;
  updateContactLinks(product);$('#detailVariant')?.addEventListener('change',()=>updateContactLinks(product));els.dialog.showModal();history.replaceState(null,'',`#product=${product.id}`);
}

async function init(){try{const response=await fetch('products.json');state.catalog=await response.json();state.products=state.catalog.products;state.filtered=[...state.products];renderChips();renderProducts();const hash=new URLSearchParams(location.hash.replace(/^#/,''));if(hash.get('product'))openProduct(hash.get('product'))}catch(error){els.count.textContent='Catalogue could not be loaded.';console.error(error)}}

els.search.addEventListener('input',()=>{state.query=els.search.value;state.visible=12;applyFilters()});
els.sort.addEventListener('change',()=>{state.sort=els.sort.value;applyFilters()});
els.load.addEventListener('click',()=>{state.visible+=12;renderProducts()});
els.clear.addEventListener('click',()=>{state.query='';state.category='All';state.visible=12;els.search.value='';applyFilters()});
$('#closeProduct').addEventListener('click',()=>els.dialog.close());
els.dialog.addEventListener('close',()=>{if(location.hash.startsWith('#product='))history.replaceState(null,'',location.pathname)});

let deferredInstall;
window.addEventListener('beforeinstallprompt',event=>{event.preventDefault();deferredInstall=event;$('#installButton').hidden=false});
$('#installButton').addEventListener('click',async()=>{if(!deferredInstall)return;deferredInstall.prompt();await deferredInstall.userChoice;deferredInstall=null;$('#installButton').hidden=true});
if('serviceWorker'in navigator)window.addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(console.error));
init();
