/* UI strings use the shared catalogue; pure Node tests retain Dutch defaults. */
var ui=globalThis.HomeInvestTranslate||((value)=>value);
// Subpages share existing editors and account controls.
const settingsSections=['koersbeheer','verwijderen','brokers','versie','beveiliging','gebruikers','dashboard','sensoren','opslag','backups'];
const settingsRoot=document.querySelector('[data-page="instellingen"]');
const settingsNav=document.createElement('div');settingsNav.id='settings-types';settingsNav.className='report-sidebar';
document.querySelector('[data-route="instellingen"]').after(settingsNav);
const passkeySettings=$('passkey-settings');
for(const [index,panel] of [...settingsRoot.children].filter(panel=>panel!==passkeySettings).entries()){
 const route='instellingen-'+settingsSections[index];
 const title=panel.querySelector('h2').textContent;
 const link=document.createElement('a');link.href='#'+route;link.dataset.route=route;link.textContent=title;settingsNav.append(link);
 if(index===0){panel.remove();continue;}
 const view=document.createElement('div');view.dataset.page=route;view.hidden=true;panel.before(view);view.append(panel);settingsRoot.after(view);
}
document.querySelector('[data-page="instellingen-beveiliging"]').append(passkeySettings);
const tasksLink=homeNode('a',ui('Taken'));tasksLink.href='#instellingen-taken';tasksLink.dataset.route='instellingen-taken';settingsNav.append(tasksLink);
const resourceLink=homeNode('a',ui('Statistieken'));resourceLink.href='#instellingen-statistieken';resourceLink.dataset.route='instellingen-statistieken';settingsNav.append(resourceLink);
const cleanupLink=homeNode('a',ui('Gegevens opschonen'));cleanupLink.href='#instellingen-opschonen';cleanupLink.dataset.route='instellingen-opschonen';settingsNav.append(cleanupLink);
settingsNav.prepend(settingsNav.querySelector('[data-route="instellingen-dashboard"]'));
for(const route of ['valuta','logs']){const link=document.querySelector('[data-route="'+route+'"]');link.querySelector('span')?.remove();settingsNav.append(link);}
const exportView=document.createElement('div');exportView.dataset.page='import-export';exportView.hidden=true;
const exportPanel=document.createElement('section');exportPanel.className='panel';exportView.append(exportPanel);
const exportNote=document.createElement('p');exportNote.textContent=ui('Exporteer transacties, dividend en kapitaalterugbetalingen van je eigen portefeuille. Kies bovenaan een brokeraccount of alle accounts. Alleen voor ingelogde admins.');exportPanel.append(exportNote);
const exportTitle=document.createElement('h2');exportTitle.textContent=ui('Exporteren');exportPanel.append(exportTitle);
for(const format of ['csv','pdf']){const a=document.createElement('a');a.className='button';a.href='api/export?format='+format;a.textContent=format.toUpperCase();exportPanel.append(a);}
settingsRoot.after(exportView);
const exportLink=document.createElement('a');exportLink.href='#import-export';exportLink.dataset.route='import-export';exportLink.textContent=ui('Exporteren');

const importNav=document.createElement('div');importNav.id='import-types';importNav.className='report-sidebar';
document.querySelector('[data-route="imports"]').after(importNav);
for(const [route,title] of [['import-trading212','Trading 212'],['import-traderepublic','Trade Republic'],['import-revolut',ui('Revolut')],['import-geschiedenis',ui('Importgeschiedenis')],['import-api',ui('API-instellingen')],['import-koppelingen',ui('Aandelenkoppelingen')],['import-beoordeling',ui('Te beoordelen')]]){
 const a=document.createElement('a');a.href='#'+route;a.dataset.route=route;a.textContent=title;importNav.append(a);
}
importNav.append(exportLink);
const transactionNav=document.createElement('div');transactionNav.id='transaction-types';transactionNav.className='report-sidebar';
document.querySelector('[data-route="transacties"]').after(transactionNav);
for(const [route,title] of [['transacties-dividend',ui('Dividend')],['transacties-omzettingen',ui('Splitsingen en omzettingen')]]){
 const link=document.createElement('a');link.href='#'+route;link.dataset.route=route;link.textContent=title;transactionNav.append(link);
}
const pageNames={'security-center':ui('Security Center'),'health-center':ui('Health Center'),'over-ons':ui('Over ons'),'import-voorbeeld':ui('Importvoorbeeld'),feedback:ui('Wensen & bugs'),account:ui('Mijn account'),'import-api':ui('API-instellingen'),aandeel:ui('Aandeel'),sector:ui('Sectoroverzicht'),'stijgers-dalers':ui('Stijgers en dalers'),transacties:ui('Transacties'),'import-beoordeling':ui('Te beoordelen'),'import-koppelingen':ui('Aandelenkoppelingen'),home:ui('Home'),aandelen:ui('Aandelen'),dividend:ui('Dividend'),rapporten:ui('Rapporten'),instellingen:ui('Instellingen'),imports:ui('Imports'),logs:ui('Logs'),valuta:ui('Valuta')};
for(const a of [...settingsNav.querySelectorAll('a'),...importNav.querySelectorAll('a'),...transactionNav.querySelectorAll('a')])pageNames[a.dataset.route]=a.textContent;
for(const [key,title] of reportDefinitions)pageNames['rapporten-'+key]=title;
function closeMenu(){document.body.removeAttribute('data-menu-open');$('sidebar').inert=window.matchMedia('(max-width:850px)').matches&&!document.body.classList.contains('locked');$('nav-overlay').hidden=true;$('menu-toggle').setAttribute('aria-expanded','false');$('menu-toggle').setAttribute('aria-label',ui('Menu openen'));}
function showPage(){
 closeAllPopups();
 let requested=location.hash.slice(1).split('?')[0];if(requested==='tmx-omboeken')requested='instellingen-koersbeheer';if(requested==='instellingen-export')requested='import-export';if(requested==='instellingen')requested='instellingen-dashboard';let page=Object.hasOwn(pageNames,requested)?requested:'home';
 if((page.startsWith('instellingen-')||page.startsWith('import-')||page==='instellingen'||page==='imports'||page==='import-koppelingen'||page==='import-beoordeling'||page==='import-api')&&accessSession?.user?.role!=='admin')page='home';
 if((page==='health-center'||page==='security-center')&&accessSession?.user?.role!=='admin')page='home';
 document.querySelector('[data-route=health-center]').hidden=accessSession?.user?.role!=='admin';
 document.querySelector('[data-route=security-center]').hidden=accessSession?.user?.role!=='admin';
 if(page==='logs'&&(accessSession?.user?.role!=='admin'||!accessSession?.enabled))page='home';
 const isSettings=page.startsWith('instellingen-')||page==='logs'||page==='valuta';settingsNav.hidden=!isSettings;document.querySelector('[data-route=instellingen]').setAttribute('aria-expanded',String(isSettings));
 const isTransactions=page==='transacties'||page.startsWith('transacties-');transactionNav.hidden=!isTransactions;document.querySelector('[data-route=transacties]').setAttribute('aria-expanded',String(isTransactions));
 const brokerPage=page.match(/^import-(trading212|traderepublic|revolut)$/);importNav.hidden=!(page==='imports'||page.startsWith('import-'));document.querySelector('[data-route=imports]').setAttribute('aria-expanded',String(!importNav.hidden));
 document.body.classList.toggle('broker-import-page',!!brokerPage);$('import-provider').disabled=!!brokerPage;
 if(brokerPage){$('import-provider').value=brokerPage[1];refreshImportAccounts();}

 const stocksPage=['aandelen','aandeel','sector','stijgers-dalers'].includes(page);
 $('stocks-nav').hidden=!stocksPage;
 document.querySelector('[data-route=aandelen]').setAttribute('aria-expanded',String(stocksPage));
 if(page!=='stijgers-dalers')clearStockMovers();
 const isReport=page==='rapporten'||page.startsWith('rapporten-');
 if(isReport){reportType=page==='rapporten'?'portfolio':page.slice(10);renderReportNavigation();}
 $('report-types').hidden=!isReport;document.querySelector('[data-route=rapporten]').setAttribute('aria-expanded',String(isReport));
 for(const view of document.querySelectorAll('[data-page]'))view.hidden=view.dataset.page!==(isReport?'rapporten':isTransactions?'transacties':page);
 for(const link of document.querySelectorAll('[data-route]')){if(link.dataset.route===page||(isReport&&link.dataset.route==='rapporten')||(isTransactions&&link.dataset.route==='transacties')||(isSettings&&link.dataset.route==='instellingen')||(brokerPage&&link.dataset.route==='imports')||(stocksPage&&link.dataset.route==='aandelen')||(page.startsWith('import-')&&link.dataset.route==='imports'))link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');}
 for(const link of document.querySelectorAll('.import-nav a')){if(link.hash==='#'+page)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');}
 if(page==='home'&&!document.body.classList.contains('home-page'))applyHomeChartPreference();
 document.body.classList.toggle('home-page',page==='home');
 document.body.classList.toggle('feedback-page',page==='feedback');
 document.body.classList.toggle('reports-page',isReport);
 document.body.classList.toggle('countries-page',page==='rapporten-countries');
 document.body.classList.toggle('dividend-page',page==='dividend');
 document.body.classList.toggle('stocks-page',stocksPage);
 document.body.classList.toggle('stocks-list-page',page==='aandelen');
 const brokerSlot={home:'home-broker-slot',aandelen:'stocks-broker-slot','stijgers-dalers':'stock-movers-broker-slot',dividend:'dividend-broker-slot',rapporten:'reports-broker-slot'}[isReport?'rapporten':page];
 $(brokerSlot||'page-header').append($('broker-filter-control'));
 if(page==='over-ons'){
  for(const image of document.querySelectorAll('[data-logo-src]')){
   image.hidden=true;
   image.onload=()=>{image.hidden=false;image.nextElementSibling.hidden=true;};
   image.src=image.dataset.logoSrc;
   delete image.dataset.logoSrc;
  }
 }
 $('broker-filter-control').hidden=page==='health-center'||page==='security-center'||page==='account'||page==='over-ons'||page==='instellingen-taken'||page==='instellingen-statistieken'||page==='instellingen-opschonen';
 updateExportLinks();
 $('page-title').textContent=pageNames[page];document.title=pageNames[page]+' · Home Invest';closeMenu();
 if(isTransactions){configureTransactionPage(page);if(state)loadTransactions();}
 if(page==='aandelen'&&state)renderStockPage();
 if(page==='aandeel'&&state)loadStockDetail();
 if(page==='sector'&&state)loadStockSector();
 if(page==='stijgers-dalers'&&state)loadStockMovers();
 if(page==='dividend'&&state)renderDividendPage();
 if(page==='home'&&state){renderHomeDashboard();requestAnimationFrame(draw);}
 if(isReport&&state)renderReports();
 if((page==='imports'||page==='import-geschiedenis'||brokerPage)&&state&&accessSession?.user?.role==='admin')loadImportHistory().catch(showImportHistoryError);
 if(page==='health-center'||page==='security-center')loadHealthCenter();
 if(page==='security-center')loadSecurityAudits();
 if(page==='feedback')loadFeedback();
 if(page==='logs')loadLogs().catch(error=>{$('logs-feedback').textContent=error.message;});
 if(page==='import-koppelingen')loadImportMappings();
 if(page==='import-beoordeling')loadImportIssues();
 if(page==='instellingen-taken')loadETFTasks();
 if(page==='instellingen-statistieken')loadResourceStats();
 if(page==='instellingen-backups')loadBackupFiles();
 if(page==='valuta')loadCurrencies();
 if(page==='instellingen-sensoren'&&state)loadHomeAssistant();
 if(page==='instellingen-koersbeheer'){renderQuoteManagement();loadConversions();}
 window.scrollTo(0,0);
}
window.addEventListener('hashchange',showPage);
function dismissMenu(){
 closeMenu();
 $('menu-toggle').focus();
}
$('menu-toggle').addEventListener('click',()=>{
 if(document.body.hasAttribute('data-menu-open')){dismissMenu();return;}
 document.body.setAttribute('data-menu-open','');
 $('sidebar').inert=false;
 $('nav-overlay').hidden=false;
 $('menu-toggle').setAttribute('aria-expanded','true');
 $('menu-toggle').setAttribute('aria-label',ui('Menu sluiten'));
 const navigation=$('sidebar');
 const links=Array.from(navigation.querySelectorAll('[data-route]')).filter(link=>link.getClientRects().length);
 (links.find(link=>link.getAttribute('aria-current')==='page')||links[0])?.focus();
});
window.matchMedia('(max-width:850px)').addEventListener('change',closeMenu);
document.querySelector('.skip-link').addEventListener('click',event=>{event.preventDefault();$('main-content').focus();});
$('nav-overlay').addEventListener('click',dismissMenu);
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'&&document.body.hasAttribute('data-menu-open'))dismissMenu();
});
document.querySelectorAll('[data-route]').forEach(link=>link.addEventListener('click',()=>{
 const fromMobileMenu=document.body.hasAttribute('data-menu-open')&&$('sidebar').contains(link);
 closeMenu();
 if(fromMobileMenu)$('main-content').focus({preventScroll:true});
}));
function updateExportLinks(){for(const a of exportPanel.querySelectorAll('a')){const url=new URL(a.href);url.searchParams.set('account_id',currentBroker);a.href=url.href;}}
function renderPages(){
 updateExportLinks();
 $('sidebar-version').textContent=ui('Versie ')+state.app_version;
 $('settings-version').textContent=state.app_version;$('settings-database').textContent=state.database_version;$('settings-interval').textContent=state.refresh_minutes+ui(' minuten');
 if(!settingsDirty)$('settings-form').elements.namedItem('default_range').value=state.settings.default_range;
 const selected=viewPreference('report-year'),years=[...new Set([...Array.from({length:6},(_,i)=>String(new Date().getFullYear()+i)),...[...state.dividends,...(state.charges||[])].filter(d=>reportDate(d.paid_on)).map(d=>d.paid_on.slice(0,4))])].sort().reverse();
 $('report-year').replaceChildren();for(const year of years){const option=document.createElement('option');option.value=year;option.textContent=year;$('report-year').append(option);}$('report-year').value=years.includes(selected)?selected:String(new Date().getFullYear());
 if(location.hash.startsWith('#rapporten'))renderReports();
 if(location.hash==='#instellingen')loadHomeAssistant();
 if(['#tmx-omboeken','#instellingen-koersbeheer'].includes(location.hash)){renderQuoteManagement();loadConversions();}
}
async function loadHomeAssistant(){
 const request=stateRequest;
 try{
  const response=await apiFetch('api/home-assistant');if(!response.ok)throw Error(ui('Home Assistant-koppeling laden mislukt.'));
  const data=await response.json();if(request!==stateRequest||accessSession?.user?.role!=='admin')return;
  $('ha-export-status').textContent=data.enabled?ui('Toegangssleutel ingesteld. Controleer ook de netwerkpoort in de app-configuratie.'):ui('Nog niet ingeschakeld. Stel de toegangssleutel en netwerkpoort hieronder in.');
  const summary=data.summary,values=Object.entries(summary.currencies).map(([currency,item])=>currency+': '+(item.complete?money(item.value,currency):ui('onvolledig')));
  values.push(ui('Totaal in euro: ')+(summary.total_eur.complete?money(summary.total_eur.value,'EUR'):ui('onvolledig; ontbrekende koersen of wisselkoersen')));
  $('ha-export-values').textContent=values.join(' · ');$('ha-export-yaml').textContent=data.configuration;
 }catch(error){if(request===stateRequest)$('ha-export-status').textContent=error.message;}
}
let settingsDirty=false;
$('settings-form').addEventListener('input',()=>{settingsDirty=true;});
$('report-year').addEventListener('change',event=>{viewPreference('report-year',event.target.value);renderReports();});
$('stock-movers-period').addEventListener('change',loadStockMovers);
$('settings-form').addEventListener('submit',async event=>{event.preventDefault();const button=event.target.querySelector('button');button.disabled=true;try{const response=await apiFetch('api/settings',{method:'POST',headers:{'Content-Type':'application/json','X-Portfolio-Request':'1'},body:JSON.stringify(Object.fromEntries(new FormData(event.target)))});if(!response.ok)throw Error(ui('Instellingen opslaan mislukt.'));settingsDirty=false;chartRange=event.target.elements.namedItem('default_range').value;syncRangeButtons();await load();$('settings-feedback').textContent=ui('Instellingen opgeslagen.');}catch(error){$('settings-feedback').textContent=error.message;}finally{button.disabled=false;}});
bindPopups();bindDividendMonth();bindFeedback();showPage();
bindTransactions();bindHomeDashboard();bindImportIssues();bindImportMappings();bindImports();bindImportDirectory();bindBrokerManagement();bindAccess();bindLogs();bindCurrencies();startSession().catch(()=>{$('status').textContent=ui('Verbinding mislukt. Herlaad de pagina.');document.body.classList.remove('booting');refreshPageLoading();});
setInterval(()=>{if(!document.hidden&&accessSession?.user)load();},120000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&accessSession?.user)load();});

let healthRequest=0,securityAuditRequest=0;
let securityCves=null;
const healthTechnicalKeys=new Set(['database','storage','authentication','passkeys','backup']); 
const healthSecurityKeys=new Set(['security_admins','security_sessions','security_login_failures','security_database_permissions','security_external_https']);
const healthLabels={
 'check.yml':'Trivy / pip-audit','codeql.yml':'CodeQL','security-audit.yml':'Gitleaks / OWASP ZAP / SBOM','passkey-tests.yml':ui('Passkeys'),
 security_admins:ui('Admin'),security_sessions:ui('Actieve sessies'),security_login_failures:ui('Mislukte inlogpogingen (24 uur)'),security_database_permissions:ui('Databasebestandsrechten'),security_external_https:ui('Extern HTTPS-certificaat'),
 database:ui('Database'),storage:ui('Opslagruimte'),authentication:ui('Gebruikersbeveiliging'),
 passkeys:ui('Passkeys'),backup:ui('Back-ups'),missing_quotes:ui('Ontbrekende koersen'),
 stale_quotes:ui('Verouderde koersen'),duplicate_trades:ui('Mogelijke dubbele transacties'),
 invalid_positions:ui('Ongeldige posities'),unusual_returns:ui('Afwijkende rendementen'),
 missing_fx:ui('Ontbrekende wisselkoersen'),pending_mappings:ui('Openstaande beurskoppelingen'),
 invalid_dividends:ui('Afwijkende dividenden'),invalid_trades:ui('Ongeldige transacties')
};
function clearHealthCenter(){
 healthRequest++;securityAuditRequest++;securityCves=null;
 $('security-cve-results').replaceChildren();$('security-certificate').replaceChildren();$('security-cve-filters').hidden=true;$('security-export-status').textContent='';
 $('health-technical').replaceChildren();$('health-financial').replaceChildren();$('health-security').replaceChildren();
 $('health-status').textContent='';$('health-summary').textContent='';$('security-center-status').textContent='';$('security-audit-results').replaceChildren();
 $('health-count').hidden=true;$('health-technical-count').textContent='';
 $('health-financial-count').textContent='';$('health-security-count').textContent='';$('health-action-status').textContent='';
 $('health-indicator').className='health-indicator health-unknown';
}
function healthStatusText(status){return ({ok:ui('OK'),warning:ui('Waarschuwing'),error:ui('Fout'),unknown:ui('Onbekend')})[status]||ui('Onbekend');}
function healthCheckDescription(item){
 if(item.key==='database')return ui('Schema')+': '+item.detail;
 if(item.key==='storage')return ui('Vrije ruimte')+': '+item.detail;
 if(item.key==='backup')return item.detail?ui('Laatste back-up')+': '+item.detail:ui('Geen back-up gevonden');
 if(item.key==='security_external_https')return item.detail||ui('Onbekend');
 if(healthSecurityKeys.has(item.key)||item.key.endsWith('.yml'))return item.detail||ui('Onbekend');
 if(item.key==='passkeys')return ui('Aantal')+': '+item.detail;
 if(item.key==='authentication')return item.status==='ok'?ui('Ingeschakeld'):ui('Controle nodig');
 return ui('Meldingen')+': '+(item.detail||'0');
}
function healthCheckElement(item){
 const card=document.createElement('article');card.className='health-check-item';card.dataset.status=item.status;
 const top=document.createElement('div');top.className='health-check-top';
 const title=document.createElement('div');title.className='health-check-title';
 const dot=document.createElement('i');dot.className='health-indicator health-'+(item.status in {ok:1,warning:1,error:1,unknown:1}?item.status:'unknown');dot.setAttribute('aria-hidden','true');
 const label=document.createElement('span');label.textContent=healthLabels[item.key]||item.key;
 title.append(dot,label);
 const status=document.createElement('span');status.className='health-check-state';status.textContent=healthStatusText(item.status);
 top.append(title,status);
 const description=document.createElement('p');description.className='health-check-description';description.textContent=healthCheckDescription(item);
 card.append(top,description);
 if(item.examples?.length){
  const details=document.createElement('details');details.className='health-check-details';
  const summary=document.createElement('summary');summary.textContent=ui('Details bekijken')+' ('+item.examples.length+')';
  const list=document.createElement('ul');
  for(const example of item.examples){const li=document.createElement('li');li.textContent=example;list.append(li);}
  details.append(summary,list);card.append(details);
 }
 return card;
}
async function loadHealthCenter(){
 const request=++healthRequest;
 $('health-summary').textContent=ui('Controles laden…');$('security-center-status').textContent=ui('Controles laden…');
 $('health-status').textContent='';
 $('health-refresh').disabled=true;$('security-refresh').disabled=true;
 try{
  const response=await apiFetch('api/health-center');
  if(!response.ok)throw Error('HTTP '+response.status);
  const data=await response.json();
  if(request!==healthRequest||accessSession?.user?.role!=='admin')return;
  $('health-technical').replaceChildren();$('health-financial').replaceChildren();$('health-security').replaceChildren();
  const healthChecks=data.checks.filter(item=>!healthSecurityKeys.has(item.key));
  const issues=healthChecks.filter(item=>item.status==='warning'||item.status==='error').length;
  const unknown=healthChecks.filter(item=>item.status!=='ok'&&item.status!=='warning'&&item.status!=='error').length;
  const overall=healthChecks.some(item=>item.status==='error')?'error':issues?'warning':unknown?'unknown':'ok';
  $('health-indicator').className='health-indicator health-'+overall;
  $('health-summary').textContent=overall==='ok'?ui('Alles in orde'):issues?String(issues)+' '+ui('aandachtspunten'):ui('Controle onvolledig');
  $('health-status').textContent=ui('Laatst gecontroleerd')+': '+new Date(data.checked_at).toLocaleString();
  $('health-count').hidden=false;
  $('health-count').textContent=String(healthChecks.length)+' '+ui('controles');
  let technical=0,financial=0,security=0;
  for(const item of data.checks){
   if(item.key==='security_external_https')continue;
   const isTechnical=healthTechnicalKeys.has(item.key);
   const isSecurity=healthSecurityKeys.has(item.key);
   $(isSecurity?'health-security':isTechnical?'health-technical':'health-financial').append(healthCheckElement(item));
   if(isSecurity)security++;else if(isTechnical)technical++;else financial++;
  }
  $('health-technical-count').textContent=String(technical)+' '+ui('controles');
  $('health-financial-count').textContent=String(financial)+' '+ui('controles');
  $('health-security-count').textContent=String(security)+' '+ui('controles');
  $('security-center-status').textContent=ui('Laatst gecontroleerd')+': '+new Date(data.checked_at).toLocaleString();
 }catch(error){
  if(request===healthRequest){
   $('health-indicator').className='health-indicator health-error';
   $('health-summary').textContent=ui('Controle mislukt');
   $('health-status').textContent=error.message;$('security-center-status').textContent=ui('Controle mislukt')+': '+error.message;
  }
 }finally{if(request===healthRequest){$('health-refresh').disabled=false;$('security-refresh').disabled=false;}}
}
$('health-refresh').addEventListener('click',loadHealthCenter);
$('security-refresh').addEventListener('click',()=>{loadHealthCenter();loadSecurityAudits();});
$('security-export').addEventListener('click',async()=>{
 const button=$('security-export');button.disabled=true;
 try{
  const results=await Promise.allSettled(['api/health-center','api/security-audits'].map(async path=>{
   const response=await apiFetch(path);if(!response.ok)throw Error('HTTP '+response.status);return response.json();
  }));
  if(accessSession?.user?.role!=='admin')return;
  const local=results[0].status==='fulfilled'?results[0].value:null;
  const audit=results[1].status==='fulfilled'?results[1].value:null;
  const report={schema_version:1,exported_at:new Date().toISOString(),app_version:audit?.version??null,
   local_checked_at:local?.checked_at??null,
   local_checks:local?.checks?.filter(item=>healthSecurityKeys.has(item.key)&&item.key!=='security_external_https').map(item=>({key:item.key,status:item.status,detail:item.detail}))??null,
   certificate:audit?.certificate?{status:audit.certificate.status,tls:audit.certificate.tls??null,expires_at:audit.certificate.expires_at??null,days:audit.certificate.days??null}:null,
   workflows:audit?.checks?.map(item=>({key:item.key,status:item.status,detail:item.detail,run_id:item.run_id}))??null,
   cves:audit?.cves?{sha:audit.cves.sha,checked_at:audit.cves.checked_at,raw_count:audit.cves.raw_count,count:audit.cves.count,fixable:audit.cves.fixable,severity:audit.cves.severity,containers:audit.cves.containers,items:audit.cves.items.map(row=>({id:row.id,image:row.image,severity:row.severity,package:row.package,installed:row.installed,fixed:row.fixed,target:row.target}))}:null,
   completeness:{local:!!local,audits:!!audit,cves:!!audit?.cves,certificate:!!audit?.certificate}};
  const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download='home-invest-security-'+new Date().toISOString().slice(0,10)+'.json';
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  $('security-export-status').textContent=(report.completeness.local&&report.completeness.cves?ui('OK'):ui('Controle onvolledig'));
 }catch{if(accessSession?.user?.role==='admin')$('security-export-status').textContent=ui('Controle mislukt');}
 finally{button.disabled=false;}
});

function renderSecurityCves(){
 const target=$('security-cve-results');target.replaceChildren();
 if(!securityCves)return;
 const all=securityCves.items||[];
 const query=$('security-cve-search').value.trim().toLowerCase();
 const severity=$('security-cve-severity').value;
 const image=$('security-cve-image').value;
 const patch=$('security-cve-patch').checked;
 const matches=all.filter(row=>(!severity||row.severity===severity)&&(!image||row.image===image)&&(!patch||row.fixed)&&(!query||[row.id,row.package,row.installed,row.fixed].join(' ').toLowerCase().includes(query)));
 const counts=document.createElement('p');counts.textContent=ui('Totaal')+': '+new Set(all.map(row=>row.id)).size+' CVE · '+ui('Meldingen')+': '+all.length+' · '+ui('Resultaten in beeld')+': '+matches.length;target.append(counts);
 const fixes=document.createElement('p');fixes.textContent=ui('Beschikbare herstelversie')+': '+all.filter(row=>row.fixed).length+' · '+ui('Geen bekende herstelversie')+': '+all.filter(row=>!row.fixed).length;target.append(fixes);
 for(const level of ['CRITICAL','HIGH','MEDIUM','LOW','UNKNOWN']){
  const rows=all.filter(row=>row.severity===level);const card=healthCheckElement({key:level,status:rows.length?(level==='CRITICAL'||level==='HIGH'?'error':level==='UNKNOWN'?'unknown':'warning'):'ok',detail:String(rows.length)});
  target.append(card);
 }
 const grouped=new Map();
 for(const row of matches){if(!grouped.has(row.id))grouped.set(row.id,[]);grouped.get(row.id).push(row);}
 for(const [id,rows] of grouped){
  const severe=rows.some(row=>row.severity==='CRITICAL'||row.severity==='HIGH');
  const available=rows.filter(row=>row.fixed).length;
  const card=healthCheckElement({key:id,status:severe?'error':rows.every(row=>row.severity==='UNKNOWN')?'unknown':'warning',detail:String(rows.length),examples:rows.map(row=>[row.image,row.severity,row.package,row.installed,row.fixed?ui('Beschikbare herstelversie')+': '+row.fixed:ui('Geen bekende herstelversie')].join(' · '))});
  const fix=document.createElement('p');fix.className='health-check-description';fix.textContent=available?ui('Beschikbare herstelversie')+': '+available+' / '+rows.length:ui('Geen bekende herstelversie');card.insertBefore(fix,card.querySelector('details'));
  target.append(card);
 }
 if(!matches.length){const empty=document.createElement('p');empty.textContent=ui('Geen meldingen voor deze filters.');target.append(empty);}
}
for(const id of ['security-cve-search','security-cve-severity','security-cve-image','security-cve-patch'])$(id).addEventListener('input',renderSecurityCves);
async function loadSecurityAudits(){
 const request=++securityAuditRequest;
 const target=$('security-audit-results');target.replaceChildren();
 $('security-certificate').replaceChildren();$('security-cve-results').replaceChildren();$('security-cve-filters').hidden=true;securityCves=null;
 try{
  const response=await apiFetch('api/security-audits');if(!response.ok)throw Error('HTTP '+response.status);
  const data=await response.json();if(request!==securityAuditRequest||accessSession?.user?.role!=='admin')return;
  const cert=data.certificate||{key:'security_external_https',status:'unknown',detail:''};
  if(cert.expires_at)cert.examples=[cert.tls,new Date(cert.expires_at).toLocaleString(appLocale()),String(cert.days)+' d'];
  $('security-certificate').append(healthCheckElement(cert));
  if(data.cves){
   securityCves=data.cves;$('security-cve-filters').hidden=false;renderSecurityCves();
  }else $('security-cve-results').append(healthCheckElement({key:'CVE',status:'unknown',detail:ui('Onbekend')}));
  for(const item of data.checks){
   const card=healthCheckElement(item);const link=document.createElement('a');
   link.href='https://github.com/ferrynl/ha-invest/actions/runs/'+item.run_id;link.target='_blank';link.rel='noopener noreferrer';link.textContent='GitHub Actions';card.append(link);target.append(card);
  }
  if(!data.checks.length)target.append(healthCheckElement({key:'GitHub Actions',status:'unknown',detail:ui('Onbekend')}));
 }catch{if(request===securityAuditRequest){target.textContent=ui('Controle mislukt');$('security-certificate').append(healthCheckElement({key:'security_external_https',status:'unknown',detail:''}));$('security-cve-results').textContent=ui('Onbekend');}}
}

async function healthAction(action){
 const request=healthRequest;
 const button=$(action==='refresh'?'health-quotes':'health-cache');
 button.disabled=true;
 try{
  const response=await apiFetch('api/health-action',{method:'POST',headers:{'Content-Type':'application/json','X-Portfolio-Request':'1'},body:JSON.stringify({action})});
  if(!response.ok)throw Error('HTTP '+response.status);
  if(request!==healthRequest||accessSession?.user?.role!=='admin')return;
  $('health-action-status').textContent=action==='refresh'?ui('Koersverversing aangevraagd.'):ui('Dashboardcache vernieuwd.');
 }catch(error){if(request===healthRequest)$('health-action-status').textContent=error.message;}
 finally{button.disabled=false;}
}
$('health-quotes').addEventListener('click',()=>healthAction('refresh'));
$('health-cache').addEventListener('click',()=>healthAction('cache'));
