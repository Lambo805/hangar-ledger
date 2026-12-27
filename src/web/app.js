{
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const uid = () => Math.random().toString(36).slice(2, 9);
/* what this device last saw, shown until the saved data arrives */
let S = {ships: [], gear: []};
try { const c = JSON.parse(localStorage.getItem('hangarLedgerCache')); if (c && Array.isArray(c.ships) && Array.isArray(c.gear)) S = c; } catch (e) {}

const SHIPS = ['Aegis Avenger Titan','Aegis Gladius','Aegis Sabre','Aegis Eclipse','Aegis Hammerhead','Aegis Vanguard Warden','Aegis Reclaimer','Aegis Retaliator','Anvil Arrow','Anvil Hornet F7C Mk II','Anvil Hornet F7A Mk II','Anvil Hurricane','Anvil Terrapin','Anvil Valkyrie','Anvil Carrack','Anvil Pisces','Anvil Asgard','Anvil Paladin','Argo MOLE','Argo RAFT','Argo MPUV','Crusader Mercury Star Runner','Crusader Ares Inferno','Crusader Ares Ion','Crusader A2 Hercules','Crusader C2 Hercules','Crusader M2 Hercules','Crusader Spirit C1','Crusader Starlifter','Drake Cutlass Black','Drake Cutlass Red','Drake Cutlass Blue','Drake Cutlass Steel','Drake Buccaneer','Drake Caterpillar','Drake Corsair','Drake Vulture','Drake Herald','Drake Cutter','Drake Golem','Drake Clipper','Esperia Talon','Esperia Prowler','Gatac Syulen','Greycat ROC','Kruger P-52 Merlin','Misc Freelancer','Misc Freelancer MAX','Misc Prospector','Misc Hull A','Misc Hull C','Misc Starfarer','Misc Fortune','Misc Reliant Kore','Misc Starlancer MAX','Mirai Fury','Mirai Guardian','Origin 100i','Origin 300i','Origin 400i','Origin 600i','Origin 890 Jump','Origin 85X','RSI Aurora MR','RSI Constellation Andromeda','RSI Constellation Taurus','RSI Constellation Aquila','RSI Mantis','RSI Polaris','RSI Scorpius','RSI Zeus Mk II CL','RSI Zeus Mk II ES','RSI Apollo','RSI Perseus','Tumbril Cyclone','Tumbril Storm','Banu Defender','Aopoa Nox','Consolidated Outland Mustang Alpha','Consolidated Outland Nomad'];
/* Locations from the Star Citizen Wiki (starcitizen.tools, CC BY-SA), Stanton, Pyro and Nyx only. ship: places with a hangar; gear: places with landing or vehicle services. */
const WLOC = {"ship":[["Area18","ArcCorp · Stanton"],["Lorville","Hurston · Stanton"],["New Babbage","microTech · Stanton"],["Orison","Crusader · Stanton"],["Baijini Point","ArcCorp · Stanton"],["Everus Harbor","Hurston · Stanton"],["Port Tressler","microTech · Stanton"],["Seraphim Station","Crusader · Stanton"],["Pyro Gateway (Stanton)","Stanton"],["Terra Gateway (Stanton)","Stanton"],["Grim HEX","Yela · Stanton"],["ARC-L1 Wide Forest Station","ArcCorp L1 · Stanton"],["ARC-L2 Lively Pathway Station","ArcCorp L2 · Stanton"],["ARC-L3 Modern Express Station","ArcCorp L3 · Stanton"],["ARC-L4 Faint Glen Station","ArcCorp L4 · Stanton"],["ARC-L5 Yellow Core Station","ArcCorp L5 · Stanton"],["CRU-L1 Ambitious Dream Station","Crusader L1 · Stanton"],["CRU-L4 Shallow Fields Station","Crusader L4 · Stanton"],["CRU-L5 Beautiful Glen Station","Crusader L5 · Stanton"],["HUR-L1 Green Glade Station","Hurston L1 · Stanton"],["HUR-L2 Faithful Dream Station","Hurston L2 · Stanton"],["HUR-L3 Thundering Express Station","Hurston L3 · Stanton"],["HUR-L4 Melodic Fields Station","Hurston L4 · Stanton"],["HUR-L5 High Course Station","Hurston L5 · Stanton"],["MIC-L1 Shallow Frontier Station","microTech L1 · Stanton"],["MIC-L2 Long Forest Station","microTech L2 · Stanton"],["MIC-L3 Endless Odyssey Station","microTech L3 · Stanton"],["MIC-L4 Red Crossroads Station","microTech L4 · Stanton"],["MIC-L5 Modern Icarus Station","microTech L5 · Stanton"],["Covalex Distribution Centre S1DC06","Hurston · Stanton"],["Covalex Distribution Centre S4DC05","microTech · Stanton"],["Cry-Astro Processing Plant 19-02","microTech · Stanton"],["Cry-Astro Processing Plant 34-12","microTech · Stanton"],["Dupree Industrial Manufacturing Facility","Hurston · Stanton"],["Greycat Stanton I Production Complex-B","Hurston · Stanton"],["Greycat Stanton IV Production Complex-A","microTech · Stanton"],["HDPC-Cassillo","Hurston · Stanton"],["HDPC-Farnesway","Hurston · Stanton"],["MicroTech Logistics Depot S4LD01","microTech · Stanton"],["MicroTech Logistics Depot S4LD13","microTech · Stanton"],["Sakura Sun Goldenrod Workcenter","microTech · Stanton"],["Sakura Sun Magnolia Workcenter","Hurston · Stanton"],["Nyx Gateway (Pyro)","Pyro"],["Stanton Gateway (Pyro)","Pyro"],["Checkmate Station","Monox L4 · Pyro"],["Dudley & Daughters","Terminus L4 · Pyro"],["Endgame","Terminus L3 · Pyro"],["Gaslight","Pyro V L2 · Pyro"],["Megumi Refueling","Terminus L5 · Pyro"],["Orbituary","Bloom · Pyro"],["Patch City","Bloom L3 · Pyro"],["Rat's Nest","Pyro V L5 · Pyro"],["Rod's Fuel 'N Supplies","Pyro V L4 · Pyro"],["Ruin Station","Terminus · Pyro"],["Starlight Service Station","Bloom L1 · Pyro"],["Levski","Delamar · Nyx"],["Pyro Gateway (Nyx)","Nyx"]],"gear":[["Area18","ArcCorp · Stanton"],["Lorville","Hurston · Stanton"],["New Babbage","microTech · Stanton"],["Orison","Crusader · Stanton"],["Baijini Point","ArcCorp · Stanton"],["Everus Harbor","Hurston · Stanton"],["Port Tressler","microTech · Stanton"],["Seraphim Station","Crusader · Stanton"],["Pyro Gateway (Stanton)","Stanton"],["Terra Gateway (Stanton)","Stanton"],["Grim HEX","Yela · Stanton"],["ARC-L1 Wide Forest Station","ArcCorp L1 · Stanton"],["ARC-L2 Lively Pathway Station","ArcCorp L2 · Stanton"],["ARC-L3 Modern Express Station","ArcCorp L3 · Stanton"],["ARC-L4 Faint Glen Station","ArcCorp L4 · Stanton"],["ARC-L5 Yellow Core Station","ArcCorp L5 · Stanton"],["CRU-L1 Ambitious Dream Station","Crusader L1 · Stanton"],["CRU-L4 Shallow Fields Station","Crusader L4 · Stanton"],["CRU-L5 Beautiful Glen Station","Crusader L5 · Stanton"],["HUR-L1 Green Glade Station","Hurston L1 · Stanton"],["HUR-L2 Faithful Dream Station","Hurston L2 · Stanton"],["HUR-L3 Thundering Express Station","Hurston L3 · Stanton"],["HUR-L4 Melodic Fields Station","Hurston L4 · Stanton"],["HUR-L5 High Course Station","Hurston L5 · Stanton"],["MIC-L1 Shallow Frontier Station","microTech L1 · Stanton"],["MIC-L2 Long Forest Station","microTech L2 · Stanton"],["MIC-L3 Endless Odyssey Station","microTech L3 · Stanton"],["MIC-L4 Red Crossroads Station","microTech L4 · Stanton"],["MIC-L5 Modern Icarus Station","microTech L5 · Stanton"],["Covalex Distribution Centre S1DC06","Hurston · Stanton"],["Covalex Distribution Centre S4DC05","microTech · Stanton"],["Cry-Astro Processing Plant 19-02","microTech · Stanton"],["Cry-Astro Processing Plant 34-12","microTech · Stanton"],["Dupree Industrial Manufacturing Facility","Hurston · Stanton"],["Greycat Stanton I Production Complex-B","Hurston · Stanton"],["Greycat Stanton IV Production Complex-A","microTech · Stanton"],["HDPC-Cassillo","Hurston · Stanton"],["HDPC-Farnesway","Hurston · Stanton"],["MicroTech Logistics Depot S4LD01","microTech · Stanton"],["MicroTech Logistics Depot S4LD13","microTech · Stanton"],["Sakura Sun Goldenrod Workcenter","microTech · Stanton"],["Sakura Sun Magnolia Workcenter","Hurston · Stanton"],["ArcCorp Mining Area 045","Wala · Stanton"],["ArcCorp Mining Area 048","Wala · Stanton"],["ArcCorp Mining Area 056","Wala · Stanton"],["ArcCorp Mining Area 061","Wala · Stanton"],["ArcCorp Mining Area 141","Daymar · Stanton"],["ArcCorp Mining Area 157","Yela · Stanton"],["Calhoun Pass Emergency Shelter","microTech · Stanton"],["Clear View Emergency Shelter","microTech · Stanton"],["Deakins Research Outpost","Yela · Stanton"],["HDMS-Anderson","Aberdeen · Stanton"],["HDMS-Bezdek","Arial · Stanton"],["HDMS-Edmond","Hurston · Stanton"],["HDMS-Hadley","Hurston · Stanton"],["HDMS-Hahn","Magda · Stanton"],["HDMS-Lathan","Arial · Stanton"],["HDMS-Norgaard","Aberdeen · Stanton"],["HDMS-Oparei","Hurston · Stanton"],["HDMS-Perlman","Magda · Stanton"],["HDMS-Pinewood","Hurston · Stanton"],["HDMS-Ryder","Ita · Stanton"],["HDMS-Stanhope","Hurston · Stanton"],["HDMS-Thedus","Hurston · Stanton"],["HDMS-Woodruff","Ita · Stanton"],["Hickes Research Outpost","Cellin · Stanton"],["Humboldt Mines","Lyria · Stanton"],["Nuiqsut Emergency Shelter","microTech · Stanton"],["Point Wain Emergency Shelter","microTech · Stanton"],["Rayari Anvik Research Outpost","Calliope · Stanton"],["Rayari Cantwell Research Outpost","Clio · Stanton"],["Rayari Deltana Research Outpost","microTech · Stanton"],["Rayari Kaltag Research Outpost","Calliope · Stanton"],["Rayari McGrath Research Outpost","Clio · Stanton"],["Shubin Mining Facility SAL-2","Lyria · Stanton"],["Shubin Mining Facility SAL-5","Lyria · Stanton"],["Shubin Mining Facility SCD-1","Daymar · Stanton"],["Shubin Mining Facility SM0-10","microTech · Stanton"],["Shubin Mining Facility SM0-13","microTech · Stanton"],["Shubin Mining Facility SM0-18","microTech · Stanton"],["Shubin Mining Facility SM0-22","microTech · Stanton"],["Terra Mills HydroFarm","Cellin · Stanton"],["Tram & Myers Mining","Cellin · Stanton"],["Nyx Gateway (Pyro)","Pyro"],["Stanton Gateway (Pyro)","Pyro"],["Checkmate Station","Monox L4 · Pyro"],["Dudley & Daughters","Terminus L4 · Pyro"],["Endgame","Terminus L3 · Pyro"],["Gaslight","Pyro V L2 · Pyro"],["Megumi Refueling","Terminus L5 · Pyro"],["Orbituary","Bloom · Pyro"],["Patch City","Bloom L3 · Pyro"],["Rat's Nest","Pyro V L5 · Pyro"],["Rod's Fuel 'N Supplies","Pyro V L4 · Pyro"],["Ruin Station","Terminus · Pyro"],["Starlight Service Station","Bloom L1 · Pyro"],["Arid Reach","Monox · Pyro"],["Ashland","Ignis · Pyro"],["Blackrock Exchange","Terminus · Pyro"],["Bueno Ravine","Bloom · Pyro"],["Bullock's Reach","Terminus · Pyro"],["Canard View","Terminus · Pyro"],["Chawla's Beach","Pyro IV · Pyro"],["Fallow Field","Pyro IV · Pyro"],["Frigid Knot","Bloom · Pyro"],["Goner's Deal","Pyro IV · Pyro"],["Jackson's Swap","Monox · Pyro"],["Kabir's Post","Ignis · Pyro"],["Kinder Plots","Terminus · Pyro"],["Last Landings","Terminus · Pyro"],["Narena's Rest","Bloom · Pyro"],["Ostler's Claim","Monox · Pyro"],["Prophet's Peak","Adir · Pyro"],["Rough Landing","Terminus · Pyro"],["Rustville","Pyro I · Pyro"],["Sacren's Plot","Pyro IV · Pyro"],["Seer's Canyon","Vatra · Pyro"],["Shepherd's Rest","Bloom · Pyro"],["Stag's Rut","Pyro I · Pyro"],["Sunset Mesa","Monox · Pyro"],["The Golden Riviera","Bloom · Pyro"],["Windfall","Bloom · Pyro"],["Yang's Place","Monox · Pyro"],["Levski","Delamar · Nyx"],["Pyro Gateway (Nyx)","Nyx"]]};
const LOCS = WLOC.ship.map(x => x[0]);
const LCTX = Object.fromEntries(WLOC.gear);
const LOC_RENAME = {'Checkmate': 'Checkmate Station'};
const fixLoc = v => { const t = String(v || '').replace(/ \(hangar\)$/, ''); return LOC_RENAME[t] || t; };
const SLOTS = ['Power plant','Cooler','Shield','Quantum drive','Weapon','Turret weapon','Gimbal mount','Turret','Missile rack','Missile','Radar','Flight controller','Module','Mining head','Mining module','Tractor beam','Other'];
const GTYPES = ['Armor - Helmet','Armor - Core','Armor - Arms','Armor - Legs','Undersuit','Backpack','Primary weapon','Sidearm','Heavy weapon','Melee','Attachment','Tool / gadget','Consumable','Clothing','Ship component','Other'];
const RAR = ['Common','Uncommon','Rare','Epic','Legendary'];
let P = null;      /* pledge details that came with a restored backup */
const readPledge = () => { const p = S.pledge; P = p && ['paints', 'items', 'ccus', 'components', 'hangars', 'other', 'ships'].every(k => Array.isArray(p[k])) ? p : null; };
const qn = s => { const m = s.match(/^(.*?) x(\d+)$/); return m ? [m[1], +m[2]] : [s, 1]; };
const MFR = {AEGS:'Aegis',ANVL:'Anvil',RSI:'RSI',DRAK:'Drake',MISC:'Misc',ORIG:'Origin',GAMA:'Gatac',KRIG:'Kruger',CNOU:'Consolidated Outland',BANU:'Banu',ESPR:'Esperia',CRUS:'Crusader',GRIN:'Greycat'};
const INS = {LTI:'LTI','120':'10-yr insurance','60':'5-yr insurance','6':'6-mo insurance','':'No insurance listed'};
Object.assign(MFR, {TMBL:'Tumbril', MRAI:'Mirai', ARGO:'Argo', XIAN:'Aopoa', VNCL:'Vanduul'});
let REF = null, RIDX = null, refMsg = '';
const refCache = new Map();
try { const t = $('#refData').textContent.trim(); if (t) REF = JSON.parse(t); } catch (e) {}
const REF0 = REF; let refOwn = false;
try { const l = JSON.parse(localStorage.getItem('hangarLedgerRef')); if (l && l.ships && (!REF || String(l.v) > String(REF.v))) { REF = l; refOwn = true; } } catch (e) {}
const nrm = v => String(v || '').toLowerCase().normalize('NFKD').replace(/[^a-z0-9]/g, '');
const toks = v => String(v || '').toLowerCase().normalize('NFKD').replace(/[^a-z0-9\s]/g, '').split(/\s+/).filter(Boolean);
const wcl = v => String(v ?? '').replace(/<ref[\s\S]*?(<\/ref>|\/>)/g, '').replace(/\[\[(?:[^|\]]*\|)?([^\]]*)\]\]/g, '$1').replace(/\{\{[^}]*\}\}/g, '').replace(/'{2,}/g, '').trim();
function slimRef(d) {
  const f = (r, k) => (r.f && r.f[k]) || '';
  const row = a => a.map(wcl);
  return {v: String(d.generated || '').slice(0, 10),
    ships: (d.vehicles || []).map(r => row([r.name, r.src_manufacturer || f(r, 'Manufacturer'), r.src_role || f(r, 'Role'), r.src_size || f(r, 'Size'), [r.src_mincrew, r.src_maxcrew].filter(Boolean).filter((x, i, a) => a.indexOf(x) === i).join('–'), r.src_cargocapacity || f(r, 'Capacity.Cargo'), r.src_pledgecost || f(r, 'Cost.Standalone'), r.src_productionstate || ''])),
    weapons: [...(d.fps_weapons || []).map(r => row([r.name, f(r, 'Manufacturer'), 'fps', f(r, 'Weapon.Type') || r.type, f(r, 'Size'), f(r, 'Weapon.Damage') || f(r, 'Melee.Damage'), f(r, 'Weapon.DPS')])),
      ...(d.ship_weapons || []).map(r => row([r.name, f(r, 'Manufacturer'), 'ship', f(r, 'Weapon.Type') || r.type, f(r, 'Size'), f(r, 'Weapon.Damage') || f(r, 'Missile.Damage'), f(r, 'Weapon.DPS')]))],
    armor: (d.armor || []).map(r => row([r.name, r.type, f(r, 'Manufacturer')])),
    locs: (d.locations || []).map(r => row([r.name, r.type, f(r, 'Location').replace(/ › /g, ' > ').replace(/^UEE space > /, '')]))};
}
function buildRefIdx() {
  refCache.clear();
  if (!REF) { RIDX = null; return; }
  RIDX = {ships: REF.ships.map(r => ({r, n: nrm(r[0])})).filter(x => x.n.length >= 3),
    gear: [...REF.weapons.filter(r => r[2] === 'fps').map(r => ({r, k: 'w'})), ...REF.armor.map(r => ({r, k: 'a'}))].map(x => ({...x, t: toks(x.r[0])}))};
}
const RKEYS = [null, null, /^role$/, /^size$/, /crew$/, /^(cargocapacity|cargo)$/, /pledgecost$/, /^productionstate$/];
function cleanRow(r) {   /* wiki rows can hold leftover template code such as "| size = large" in the role column */
  const out = r.map(c => String(c ?? '').replace(/<!--[\s\S]*?(-->|$)/g, '').trim());
  for (let i = 1; i < out.length; i++) {
    const c = out[i]; if (!/\|/.test(c)) continue;
    out[i] = c.slice(0, c.indexOf('|')).replace(/[–\s]+$/, '');
    for (const m of c.matchAll(/\|\s*(\w+)\s*=\s*([^|–]*)/g)) { const k = RKEYS.findIndex(x => x && x.test(m[1])), v = m[2].trim(); if (k > 0 && v && (!out[k] || /\|/.test(out[k]))) out[k] = v; }
  }
  if (out[1] && !/^[A-Z]{3,5}$/.test(out[1]) && /[=|]/.test(out[1])) out[1] = '';
  return out;
}
const cleanRef = () => { if (REF && REF.ships) REF.ships = REF.ships.map(cleanRow); };
cleanRef(); buildRefIdx();

/* RSI ship data fetched on the PC by "Get Ship Data" (Unofficial Star Citizen API): only ships in this ledger */
let SD = null, shipMsg = '';
const okShips = d => d && d.kind === 'hangar-ledger-ships' && d.ships && typeof d.ships === 'object' && !Array.isArray(d.ships);
{ const c = []; try { c.push(JSON.parse(localStorage.getItem('hangarLedgerShips'))); } catch (e) {}
  SD = c.filter(okShips).sort((a, b) => String(b.updated || '').localeCompare(String(a.updated || '')))[0] || null; }
const sdOf = name => { const k = nrm(name); return SD && Object.hasOwn(SD.ships, k) ? SD.ships[k] : null; };
const sdStock = name => { const d = sdOf(name); return d && Array.isArray(d.stock) ? d.stock : []; };
const picUrl = new Map();
function pic(name, cls) {
  const d = sdOf(name), m = d && /^data:(image\/(?:jpeg|png|webp|gif));base64,([A-Za-z0-9+/=]+)$/.exec(d.img || ''); if (!m) return '';
  const k = nrm(name);
  if (!picUrl.has(k)) try { picUrl.set(k, URL.createObjectURL(new Blob([Uint8Array.from(atob(m[2]), x => x.charCodeAt(0))], {type: m[1]}))); } catch (e) { return ''; }
  return `<img class="${cls}" src="${picUrl.get(k)}" alt="${esc(name)}">`;
}
/* 3D models, if they have been built on this PC: ship name -> {cls, name}, or null when there is none */
const models = new Map();
async function askModels() {
  const names = [...new Set(S.ships.map(s => s.name))].filter(n => n && !models.has(n));
  if (!names.length || !info || !info.models || !info.models.count) return;
  names.forEach(n => models.set(n, null));
  const d = await hangar.api('ship-models', {names}).catch(() => { names.forEach(n => models.delete(n)); return {}; });
  if (names.filter(n => d[n] && models.set(n, d[n])).length) redrawFleet();
}
const redrawFleet = () => { if (tab === 'fleet' && !(document.activeElement && document.activeElement.closest('#fleet input, #fleet select'))) render(); };
/* a picture of each ship, drawn once from its model and then kept by this browser */
const shots = new Map(), SHOTS = 'ship-pictures-1';
let shooter = null, shooting = false;
const shotKey = m => `/ship-picture/${encodeURIComponent(m.cls)}?${m.made}`;
const canvas3d = cls => { const c = document.createElement('canvas'); c.className = cls; return c; };
function shipPic(s) {
  const m = models.get(s.name);
  if (!m) return pic(s.name, 'pic') || (info && info.models && info.models.count ? '<div class="pic none">No 3D model of this ship yet</div>' : '');
  const url = shots.get(shotKey(m));
  return `<div class="pic ship3" data-cls="${esc(m.cls)}" data-made="${m.made}" data-name="${esc(s.name)}" role="button" tabindex="0" aria-label="Turn the ${esc(s.name)} in 3D" title="Click to turn it${nrm(m.name) === nrm(s.name) ? '' : '. Model: ' + esc(m.name)}">${url ? `<img src="${url}" alt="">` : ''}</div>`;
}
async function takePics() {
  if (shooting) return;
  shooting = true;
  try {
    for (;;) {
      const el = tab === 'fleet' && [...document.querySelectorAll('.ship3:not([data-done])')].find(x => !x.querySelector('img'));
      if (!el) break;
      const m = {cls: el.dataset.cls, made: el.dataset.made}, k = shotKey(m);
      let blob = null;
      const kept = await caches.open(SHOTS).catch(() => null), had = kept && await kept.match(k);
      if (had) blob = await had.blob();
      else {
        shooter ||= createShip3D({box: $('#fleet'), canvas: canvas3d(''), tagBox: document.createElement('div'), note: document.createElement('span'), front: true});
        blob = await shooter.picture(m.cls, '', 880, 440);
        if (blob && kept) await kept.put(k, new Response(blob)).catch(() => {});
      }
      if (blob) shots.set(k, URL.createObjectURL(blob));
      document.querySelectorAll('.ship3').forEach(x => { if (x.dataset.cls !== m.cls) return; x.dataset.done = 1; if (blob && !x.querySelector('img')) { const i = new Image(); i.alt = ''; i.src = shots.get(k); x.prepend(i); } });
    }
  } catch (e) { console.error('ship pictures:', e); }
  shooting = false;
}
document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.classList && e.target.classList.contains('ship3')) turn(e.target); });
document.addEventListener('click', e => { const p = e.target.closest && e.target.closest('.ship3'); if (p) turn(p); });
/* click a picture: that ship turns in 3D, right there in its card */
let turner = null, turnBox = null;
function turn(el) {
  const m = models.get(el.dataset.name); if (!m || el.contains(turnBox)) return;
  if (!turnBox) {
    turnBox = document.createElement('div'); turnBox.className = 'turn';
    const c = canvas3d(''); turnBox.append(c);
    turner = createShip3D({box: turnBox, canvas: c, tagBox: document.createElement('div'), note: document.createElement('span'), front: true});
  }
  document.querySelectorAll('.ship3.on').forEach(x => x.classList.remove('on'));
  el.append(turnBox); el.classList.add('on');
  turner.update({class_name: m.cls, name: m.name, flight: {state: {gear: 'RETRACTED'}}});
}
/* the one ship in the ledger that you're in right now, if it's clear which */
function aboardId() {
  if (!info || !info.aboard) return null;
  const a = nrm(info.aboard), same = S.ships.filter(s => nrm(s.name) === a), near = same.length ? same : S.ships.filter(s => samePart(s.name, info.aboard));
  return near.length === 1 ? near[0].id : null;
}
const samePart = (a, b) => { a = nrm(a); b = nrm(b); return a.length > 2 && b.length > 2 && (a.includes(b) || b.includes(a)); };
const usd = v => '$' + (+v).toLocaleString();
/* one set of specs per ship: RSI data first, then the wiki */
function facts(name) {
  const d = sdOf(name), r = refShip(name), num = v => { const m = String(v ?? '').replace(/,/g, '').match(/\d+(\.\d+)?/); return m ? +m[0] : null; };
  const wsize = r ? String(r[3]).replace(/\s*\(.*$/, '').toLowerCase() : '';
  const f = {type: '', role: r ? r[2] : '', size: wsize, crew: r ? r[4] : '', cargo: r ? num(r[5]) : null, price: r ? num(r[6]) : null, status: r ? r[7] : '', src: r ? 'Star Citizen Wiki: ' + r[0] : ''};
  if (d) {
    if (d.type) f.type = String(d.type).toLowerCase(); if (d.focus) f.role = d.focus; if (d.size) f.size = String(d.size).toLowerCase();
    if (d.crew) f.crew = d.crew; if (d.cargo != null) f.cargo = +d.cargo; if (d.price) f.price = +d.price; if (d.status) f.status = String(d.status).replace(/-/g, ' ');
    f.src = 'RSI: ' + d.name + (d.exact === false ? ' (closest match)' : '');
  }
  f.maxCrew = Math.max(0, ...String(f.crew).split(/[^0-9]+/).filter(Boolean).map(Number)); return f;
}
const refLocNames = () => REF ? REF.locs.map(r => r[0]) : [];
function refShip(name) {
  if (!RIDX) return null; const key = 's:' + name; if (refCache.has(key)) return refCache.get(key);
  const full = nrm(name), tail = nrm(String(name).split(' ').slice(1).join(' '));
  let best = null, bs = 0;
  for (const x of RIDX.ships) { let sc = 0; if (full.includes(x.n)) sc = x.n.length; else if (tail.length >= 4 && x.n.includes(tail)) sc = tail.length - 0.5; if (sc > bs) { bs = sc; best = x.r; } }
  refCache.set(key, best); return best;
}
function refGear(name) {
  if (!RIDX) return null; const key = 'g:' + name; if (refCache.has(key)) return refCache.get(key);
  const it = new Set(toks(name)); let best = null, bs = 0;
  for (const x of RIDX.gear) { if (x.t.length < 2 || x.t.length < it.size - 3) continue; if (x.t.length > bs && x.t.every(w => it.has(w))) { bs = x.t.length; best = x; } }
  refCache.set(key, best); return best;
}
function refGearType(x) {
  const s = String(x.k === 'a' ? x.r[1] + ' ' + x.r[0] : x.r[3]).toLowerCase();
  if (x.k === 'a') { if (/undersuit|flight suit/.test(s)) return 'Undersuit'; if (/backpack/.test(s)) return 'Backpack'; if (/helmet/.test(s)) return 'Armor - Helmet'; if (/torso|core/.test(s)) return 'Armor - Core'; if (/\blegs?\b/.test(s)) return 'Armor - Legs'; if (/\barms?\b/.test(s)) return 'Armor - Arms'; return null; }
  if (/knife|melee/.test(s)) return 'Melee'; if (/pistol/.test(s)) return 'Sidearm'; if (/grenade launcher|lmg|launcher|railgun/.test(s)) return 'Heavy weapon'; if (/grenade|mine/.test(s)) return 'Consumable'; return 'Primary weapon';
}
const cap = v => String(v).charAt(0).toUpperCase() + String(v).slice(1);
function refShipLine(s) {
  const f = facts(s.name);
  const bits = [f.type && cap(f.type), f.role, f.size && (isNaN(f.size) ? cap(f.size) : 'Size ' + f.size), f.crew && 'Crew ' + f.crew, f.cargo ? f.cargo.toLocaleString() + ' SCU' : '', f.price ? usd(f.price) : '', f.status && !/flight ready/i.test(f.status) ? cap(f.status) : ''].filter((x, i, a) => x && a.findIndex(y => String(y).toLowerCase() === String(x).toLowerCase()) === i);
  return bits.length ? `<div class="meta" title="${esc(f.src)}">${bits.map(b => `<span class="chip" style="background:transparent;border:1px solid var(--line);white-space:normal">${esc(b)}</span>`).join('')}</div>` : '';
}
function stockLine(s) {
  const st = sdStock(s.name); if (!st.length) return '';
  return `<details class="rsi"><summary>RSI listed stock parts (${st.length})</summary><ul class="comps">${st.map(c => `<li><em>${esc(c.slot)}</em><b>${c.qty > 1 ? esc(c.qty) + '× ' : ''}${esc(c.item)}${c.size ? ' · ' + esc(c.size) : ''}</b></li>`).join('')}</ul><p class="note" style="margin:6px 0 0">From RSI's website. The game may differ until a loadout scan confirms it.</p></details>`;
}
function refGearLine(g) {
  const x = refGear(g.name); if (!x) return ''; const r = x.r;
  const bits = x.k === 'a' ? [r[2], r[1]] : [r[1], r[3], r[4] && 'S' + r[4], r[5] && r[5] + ' dmg', r[6] && r[6] + ' DPS'];
  return `<div class="note" style="margin:2px 0 0">${esc(bits.filter(Boolean).join(' · '))}</div>`;
}
const shipNames = () => [...new Set([...SHIPS, ...(REF ? REF.ships.map(r => ((MFR[r[1]] || r[1] || '') + ' ' + r[0]).trim()) : []), ...S.ships.map(s => s.name)])].sort();
function setLists() {
  $('#shipList').innerHTML = shipNames().map(s => `<option value="${esc(s)}">`).join('');
  $('#gearList').innerHTML = REF ? [...new Set([...REF.weapons.filter(r => r[2] === 'fps'), ...REF.armor].map(r => r[0]))].sort().map(s => `<option value="${esc(s)}">`).join('') : '';
}
function setRef(r) {
  REF = r || REF0; refOwn = !!r; cleanRef(); buildRefIdx();
  try { if (r) localStorage.setItem('hangarLedgerRef', JSON.stringify(r)); else localStorage.removeItem('hangarLedgerRef'); } catch (e) {}
  setLists();
}
const shipName = (n, m) => n === 'Hercules Starlifter A2' ? 'Crusader A2 Hercules' : (MFR[m] || m) + ' ' + n;
function gearType(n) {
  n = n.replace(/\b(Kastak|Apocalypse|KnightBridge) Arms\b/gi, '');   /* maker names, not arm armor */
  if (/Coin|Display|Model|Miniature|Poster|Pennant|Painting|Flag|Envelope|Plushie|Party Animal|Kiddie|Toy |Dashbot|Nightstand|Lamp|Planter|Banner|Trophy|Globe|Magazine|Beard Moss|Whiskey|Badge|Fish|Meditation Focus|Kopion|Rack|Pistol Case|Statue|Bust|Specimen Tank|Skull (?:Table|Couch|Lounge Chair)|Plushy|H-DECO|^Ochelo$/i.test(n)) return null;
  if (/T-Shirt|Jacket|Sweater|Shoes|Jumpsuit|\bHat\b|Glasses|Monocle|Balaclava|Mask/i.test(n)) return 'Clothing';
  if (/Undersuit|Flight Suit/i.test(n)) return 'Undersuit';
  if (/Backpack/i.test(n)) return 'Backpack';
  if (/Helmet/i.test(n)) return 'Armor - Helmet';
  if (/\bCore\b/i.test(n)) return 'Armor - Core';
  if (/\bArms\b/i.test(n)) return 'Armor - Arms';
  if (/\bLegs\b/i.test(n)) return 'Armor - Legs';
  if (/Knife/i.test(n)) return 'Melee';
  if (/LMG|Grenade Launcher/i.test(n)) return 'Heavy weapon';
  if (/Pistol/i.test(n)) return 'Sidearm';
  if (/Rifle|Shotgun|SMG/i.test(n)) return 'Primary weapon';
  if (/Optic/i.test(n)) return 'Attachment';
  if (/Flare/i.test(n)) return 'Consumable';
  if (/Multi-Tool|\bSRT\b|Tractor Beam|Medic|Medical|Fabricator/i.test(n)) return 'Tool / gadget';
  return null;
}
let seeded = false;
/* HangarXPLOR ship list (shiplist.json): adds new pledge ships, updates changed ones, never deletes */
const okPledges = d => Array.isArray(d) && d.length > 0 && d.every(x => x && typeof x.name === 'string' && x.pledge_id && x.manufacturer_code);
function applyPledges(list, v) {
  const used = new Set(), added = [], changed = [], rows = [];
  const own = S.ships.filter(s => s.source === 'Pledge');
  const maker = s => nrm(String(s).split(' ')[0]);
  const items = list.map(x => { const name = shipName(x.name.trim(), String(x.manufacturer_code)); return {x, name, s: null, pledge: String(x.pledge_name || '').replace(/^(Standalone Ships?|Packs?|Package|Add-Ons) - /, '').trim()}; });
  const take = test => items.forEach(it => { if (!it.s) { it.s = own.find(s => !used.has(s.id) && test(it, s)) || null; if (it.s) used.add(it.s.id); } });
  take((it, s) => s.pid === String(it.x.pledge_id) && nrm(s.name) === nrm(it.name));
  take((it, s) => nrm(s.name) === nrm(it.name) && s.notes === 'Pledge: ' + it.pledge);
  take((it, s) => nrm(s.name) === nrm(it.name));
  take((it, s) => maker(s.name) === maker(it.name) && nrm(it.x.name).length > 3 && nrm(s.name).endsWith(nrm(it.x.name)));
  items.forEach(it => {
    const t = Date.parse(it.x.pledge_date + ' UTC'), since = isNaN(t) ? '' : new Date(t).toISOString(), pid = String(it.x.pledge_id), note = 'Pledge: ' + it.pledge;
    let s = it.s;
    if (!s) { s = {id: uid(), rsi: 1, name: it.name, nick: '', source: 'Pledge', ins: it.x.lti ? 'LTI' : 'No insurance listed', loc: '', livery: 'Stock', notes: note, comps: [], since}; S.ships.push(s); used.add(s.id); added.push(s.name); }
    else if (s.pid ? s.pid !== pid : /^Pledge: /.test(s.notes || '') && s.notes !== note) {   /* same ship type, different pledge: a new ship in game */
      s.ins = it.x.lti ? 'LTI' : 'No insurance listed'; if (!s.notes || /^Pledge: /.test(s.notes)) s.notes = note;
      s.since = since; s.loc = ''; delete s.eid; delete s.seen; delete s.status; changed.push(s.name);
    } else if (it.x.lti) s.ins = 'LTI';
    s.pid = pid; rows.push([s.name, s.ins || '', it.pledge]);
  });
  S.pl = {v, ships: rows};
  return {added, changed, gone: own.filter(s => !used.has(s.id)).map(s => s.name)};
}
function startup() {
[...S.ships, ...S.gear].forEach(x => { if (x.loc) { const f = fixLoc(x.loc); if (f !== x.loc) { x.loc = f; seeded = true; } } });
}
setLists();

let tab = 'fleet', fq = '', floc = '', gq = '', gtype = '', grar = '', gloc = '';

function allLocs() {
  const set = new Set(['On person', 'Home location', ...WLOC.gear.map(x => x[0])]);
  S.ships.forEach(s => { if (s.loc) set.add(s.loc); set.add((s.nick || s.name) + ' (ship)'); });
  S.gear.forEach(g => g.loc && set.add(g.loc));
  return [...set];
}
const upCount = s => s.comps.filter(c => c.stock === false).length + (s.livery && s.livery !== 'Stock' ? 1 : 0);
const opts = (arr, sel, blank) => (blank ? `<option value="">${blank}</option>` : '') + arr.map(v => `<option${v === sel ? ' selected' : ''}>${esc(v)}</option>`).join('');

function render() {
  readPledge();
  if (info && !info.settings.setup) { drawSetup(); return; }
  $('#locList').innerHTML = allLocs().map(s => `<option value="${esc(s)}"${LCTX[s] ? ` label="${esc(LCTX[s])}"` : ''}>`).join('');
  $('#shipLocList').innerHTML = WLOC.ship.map(([n, c]) => `<option value="${esc(n)}" label="${esc(c)}">`).join('');
  const up = S.ships.filter(s => upCount(s) > 0).length;
  const items = S.gear.reduce((a, g) => a + (+g.qty || 1), 0);
  $('#stats').innerHTML = [[S.ships.length, 'ships'], [up, 'upgraded'], [items, 'gear items'], [new Set([...S.ships.map(s => s.loc), ...S.gear.map(g => g.loc)].filter(Boolean)).size, 'locations']]
    .map(([n, l]) => `<div class="stat"><b>${n}</b><span>${l}</span></div>`).join('');
  document.querySelectorAll('.tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.tab === tab));
  ['live', 'fleet', 'gear', 'where', 'pledges', 'data', 'settings'].forEach(t => $('#' + t).hidden = t !== tab);
  document.body.classList.toggle('onlive', tab === 'live');
  if (tab !== 'live') $('#live').replaceChildren();      /* no telemetry is sent while nobody looks */
  ({live: rLive, fleet: rFleet, gear: rGear, where: rWhere, pledges: rPledges, data: rData, settings: rSettings})[tab]();
}

/* filters and sort orders, remembered per browser */
const VIEW_KEY = 'hangarLedgerView';
let F = {}; try { F = JSON.parse(localStorage.getItem(VIEW_KEY) || '{}') || {}; } catch (e) { F = {}; }
if (F.tab === 'live') tab = 'live';      /* opens where it was last left */
const setF = (k, v) => { F[k] = v; try { localStorage.setItem(VIEW_KEY, JSON.stringify(F)); } catch (e) {} };
const mfrOf = s => String(s.name || '').split(' ')[0];
const sysOf = loc => !loc || loc === 'Unknown' ? 'Unknown' : LCTX[loc] ? String(LCTX[loc]).split(' · ').pop() : 'Other';
const vsel = (k, label, values) => `<select class="vf" data-k="${k}" aria-label="${esc(label)}">${opts(values, F[k] || '', label)}</select>`;
const vsort = (k, pairs, def) => `<select class="vf" data-k="${k}" aria-label="Sort">${pairs.map(([v, l]) => `<option value="${v}"${v === (F[k] || def) ? ' selected' : ''}>Sort: ${esc(l)}</option>`).join('')}</select>`;
const vcount = (shown, total, keys, noun) => `<p class="vcount">Showing ${shown} of ${total} ${noun}${keys.some(k => F[k]) ? ` <button class="vclear" data-keys="${keys.join(',')}">Clear filters</button>` : ''}</p>`;
const NOLOC = '(No location)';
const CREW = {'Solo': n => n === 1, '2–3 crew': n => n === 2 || n === 3, '4+ crew': n => n >= 4};
const CARGO = {'No cargo': n => n === 0, 'Up to 50 SCU': n => n > 0 && n <= 50, '51–200 SCU': n => n > 50 && n <= 200, 'Over 200 SCU': n => n > 200};
const SPECF = ['ftype', 'fsize', 'fcrew', 'fcargo'];

const sampleNote = () => S.sample ? '<p class="note">Sample entries are shown to start; edit or delete them, or clear them on the Import tab.</p>' : '';

/* the live dashboard (dash.html), inside this window */
function rLive() {
  if ($('#live').firstChild) return;
  const f = document.createElement('iframe'); f.title = 'Live dashboard'; f.src = '/dash'; $('#live').append(f);
}

function rFleet() {
  const q = fq.toLowerCase();
  const custom = s => !!(s.livery && s.livery !== 'Stock');
  const list = S.ships.filter(s => (!F.floc || (s.loc || NOLOC) === F.floc) && (!F.fsrc || s.source === F.fsrc) && (!F.fmfr || mfrOf(s) === F.fmfr)
    && (!F.fstat || (s.status || 'No status') === F.fstat) && (!F.fliv || (F.fliv === 'Custom livery') === custom(s))
    && (!F.fupg || (F.fupg === 'Upgraded') === (upCount(s) > 0))
    && (!F.ftype || facts(s.name).type === F.ftype.toLowerCase()) && (!F.fsize || facts(s.name).size === F.fsize.toLowerCase())
    && (!F.fcrew || CREW[F.fcrew]?.(facts(s.name).maxCrew)) && (!F.fcargo || CARGO[F.fcargo]?.(facts(s.name).cargo))
    && (!q || [s.name, s.nick, facts(s.name).role, facts(s.name).type, s.livery, s.loc, s.notes, ...s.comps.map(c => c.item)].join(' ').toLowerCase().includes(q)));
  const nm = s => String(s.nick || s.name).toLowerCase(), byName = (a, b) => nm(a).localeCompare(nm(b));
  list.sort({name: byName, 'name-d': (a, b) => byName(b, a), loc: (a, b) => (a.loc || '~').localeCompare(b.loc || '~') || byName(a, b),
    mfr: (a, b) => mfrOf(a).localeCompare(mfrOf(b)) || byName(a, b), seen: (a, b) => String(b.seen || '').localeCompare(String(a.seen || '')) || byName(a, b),
    cargo: (a, b) => (facts(b.name).cargo || 0) - (facts(a.name).cargo || 0) || byName(a, b), price: (a, b) => (facts(b.name).price || 0) - (facts(a.name).price || 0) || byName(a, b),
    upg: (a, b) => upCount(b) - upCount(a) || byName(a, b), source: (a, b) => String(a.source).localeCompare(String(b.source)) || byName(a, b)}[F.fsort || 'name'] || byName);
  const uniq = f => [...new Set(S.ships.map(f))].filter(Boolean).sort();
  askModels(); setTimeout(takePics); const here = aboardId();
  $('#fleet').innerHTML = `${sampleNote()}<div class="bar"><input id="fq" type="search" placeholder="Search ships, components, liveries, notes" value="${esc(fq)}"><button class="pri" id="addShip">Add ship</button></div>
  <div class="bar filters">${vsel('floc', 'All locations', uniq(s => s.loc || NOLOC))}${vsel('fmfr', 'All makers', uniq(mfrOf))}${vsel('fsrc', 'All sources', uniq(s => s.source))}${vsel('fstat', 'Any status', uniq(s => s.status || 'No status'))}${vsel('fliv', 'Any livery', ['Custom livery', 'Stock livery'])}${vsel('fupg', 'Stock or upgraded', ['Upgraded', 'All stock'])}${vsort('fsort', [['name', 'Name A–Z'], ['name-d', 'Name Z–A'], ['loc', 'Location'], ['mfr', 'Maker'], ['source', 'Source'], ['seen', 'Last seen in game'], ['upg', 'Most upgraded'], ['cargo', 'Most cargo'], ['price', 'Highest price']], 'name')}<button class="vmore" aria-expanded="${!!F.more}">${F.more ? 'Hide ship specs' : 'Filter by ship specs'}</button></div>
  ${F.more || SPECF.some(k => F[k]) ? `<div class="bar filters">${uniq(s => facts(s.name).type).length ? vsel('ftype', 'Any role', uniq(s => cap(facts(s.name).type))) : ''}${vsel('fsize', 'Any size', uniq(s => cap(facts(s.name).size)))}${vsel('fcrew', 'Any crew', Object.keys(CREW))}${vsel('fcargo', 'Any cargo', Object.keys(CARGO))}</div>` : ''}
  ${vcount(list.length, S.ships.length, ['floc', 'fmfr', 'fsrc', 'fstat', 'fliv', 'fupg', ...SPECF], 'ships')}${shipMsg ? `<p class="syncmsg">${esc(shipMsg)}</p>` : ''}<div hidden></div>${syncMsg ? `<p class="syncmsg">${esc(syncMsg)}</p>` : ''}${inboxPanel()}${reviewPanel()}${pendingPanel()}` +
    (list.length ? `<div class="grid">${list.map(s => {
      const n = upCount(s);
      return `<article class="card">${shipPic(s)}<div><h3>${esc(s.nick || s.name)}</h3>${s.nick ? `<div class="note" style="margin:2px 0 0">${esc(s.name)}</div>` : ''}</div>
      <div class="meta">${s.id === here ? '<span class="chip now">You\'re in it now</span>' : ''}<span class="chip">${esc(s.loc || (s.status === 'Deliverable' ? 'Any ASOP' : 'Unknown'))}</span><span class="chip">${esc(s.source)}</span>${s.ins ? `<span class="chip">${esc(s.ins)}</span>` : ''}${s.status ? `<span class="chip ${/Destroyed|Claim|Impound/.test(s.status) ? 'up' : ''}">${esc(s.status)}</span>` : ''}${s.seen ? `<span class="chip seen">Seen in game ${esc(String(s.seen).slice(0, 10))}</span>` : ''}<span class="chip ${s.livery && s.livery !== 'Stock' ? 'up' : ''}">Livery: ${esc(s.livery || 'Stock')}</span><span class="chip ${n ? 'up' : s.comps.length && s.comps.every(c => c.stock) ? 'st' : ''}">${n ? n + ' upgraded' : !s.comps.length ? 'Loadout not scanned' : s.comps.every(c => c.stock) ? 'All stock' : 'Loadout logged'}</span></div>${refShipLine(s)}
      ${s.comps.length ? `<div class="strip" aria-hidden="true">${s.comps.map(c => `<i class="${c.stock ? '' : c.stock === false ? 'u' : 'n'}"></i>`).join('')}</div>
      <ul class="comps">${runs(s.comps).map(([c, n]) => `<li class="${c.stock === false ? 'u' : ''}"><em>${FITTED.includes(c.slot) ? '└ ' : ''}${esc(c.slot)}</em><b>${n > 1 ? n + '× ' : ''}${esc(c.item || '—')}${c.grade ? ' · ' + esc(c.grade) : ''}${c.stock === false ? ' ▲' : ''}</b></li>`).join('')}</ul>` : (sdStock(s.name).length ? '' : '<p class="note">No components logged yet.</p>')}${stockLine(s)}
      ${s.notes ? `<p class="note">${esc(s.notes)}</p>` : ''}
      <div class="act"><button data-edit-ship="${esc(s.id)}">Edit</button></div></article>`;
    }).join('')}</div>` : `<div class="empty">${S.ships.length ? 'No ships match these filters.' : 'No ships yet. Bring in your hangar on the Import &amp; backup tab, add a ship yourself, or fly one in game and it will show up here.'}</div>`);
}

function rGear() {
  const q = gq.toLowerCase();
  const rr = g => g.rarity || 'Unknown rarity', byN = (a, b) => a.name.localeCompare(b.name);
  const list = S.gear.filter(g => (!F.gtype || g.type === F.gtype) && (!F.grar || rr(g) === F.grar) && (!F.gloc || (g.loc || NOLOC) === F.gloc)
    && (!F.gsys || sysOf(g.loc) === F.gsys) && (!q || [g.name, g.notes, g.loc, g.type].join(' ').toLowerCase().includes(q)));
  list.sort({auto: (a, b) => String(b.auto || '').localeCompare(String(a.auto || '')) || byN(a, b), rar: (a, b) => RAR.indexOf(b.rarity) - RAR.indexOf(a.rarity) || byN(a, b), name: byN, 'name-d': (a, b) => byN(b, a),
    type: (a, b) => String(a.type).localeCompare(String(b.type)) || byN(a, b), loc: (a, b) => String(a.loc || '~').localeCompare(String(b.loc || '~')) || byN(a, b),
    qty: (a, b) => (+b.qty || 1) - (+a.qty || 1) || byN(a, b)}[F.gsort || 'rar'] || byN);
  const guniq = f => [...new Set(S.gear.map(f))].filter(Boolean).sort();
  $('#gear').innerHTML = `${sampleNote()}<div class="bar"><input id="gq" type="search" placeholder="Search gear" value="${esc(gq)}"><button class="pri" id="addGear">Add item</button></div>
  <div class="bar filters">${vsel('gtype', 'All types', guniq(g => g.type))}${vsel('grar', 'Any rarity', [...RAR, 'Unknown rarity'].filter(r => S.gear.some(g => rr(g) === r)))}${vsel('gloc', 'All locations', guniq(g => g.loc || NOLOC))}${vsel('gsys', 'All systems', guniq(g => sysOf(g.loc)))}${vsort('gsort', [['rar', 'Rarity'], ['name', 'Name A–Z'], ['name-d', 'Name Z–A'], ['type', 'Type'], ['loc', 'Location'], ['qty', 'Quantity'], ['auto', 'Newest from game']], 'rar')}</div>
  ${vcount(list.length, S.gear.length, ['gtype', 'grar', 'gloc', 'gsys'], 'items')}` +
    (list.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Item</th><th>Type</th><th>Rarity</th><th class="n">Qty</th><th>Location</th><th>Notes</th><th></th></tr></thead><tbody>${list.map(g => `<tr><td><b>${esc(g.name)}</b>${g.auto ? ` <span class="chip seen">From game ${esc(String(g.auto).slice(0, 10))}</span>` : ''}${refGearLine(g)}</td><td>${esc(g.type)}</td><td class="r r-${esc(g.rarity)}">${esc(g.rarity) || '—'}</td><td class="n">${esc(g.qty)}</td><td>${esc(g.loc)}</td><td>${esc(g.notes)}</td><td><button data-edit-gear="${esc(g.id)}">Edit</button></td></tr>`).join('')}</tbody></table></div>` : `<div class="empty">${S.gear.length ? 'No gear matches these filters.' : 'No gear yet. What you wear, buy or store in game shows up here by itself.'}</div>`);
}

function rWhere() {
  const map = {};
  S.ships.forEach(s => (map[s.loc || 'Unknown'] ||= {s: [], g: []}).s.push(s));
  S.gear.forEach(g => (map[g.loc || 'Unknown'] ||= {s: [], g: []}).g.push(g));
  const wq = String(F.wq || '').toLowerCase(), show = F.wshow || '';
  const total = Object.keys(map).length;
  const keys = Object.keys(map).filter(k => (!F.wsys || sysOf(k === 'Unknown' ? '' : k) === F.wsys)
      && (show !== 'Ships only' || map[k].s.length) && (show !== 'Gear only' || map[k].g.length)
      && (!wq || k.toLowerCase().includes(wq) || map[k].s.some(s => String(s.nick || s.name).toLowerCase().includes(wq)) || map[k].g.some(g => g.name.toLowerCase().includes(wq))))
    .sort(F.wsort === 'az' ? (a, b) => a.localeCompare(b) : (a, b) => (map[b].s.length + map[b].g.length) - (map[a].s.length + map[a].g.length));
  if (show === 'Ships only') keys.forEach(k => { map[k] = {s: map[k].s, g: []}; });
  if (show === 'Gear only') keys.forEach(k => { map[k] = {s: [], g: map[k].g}; });
  const bar = `<div class="bar"><input id="wq" type="search" placeholder="Search places, ships or gear" value="${esc(F.wq || '')}"></div><div class="bar filters">${vsel('wsys', 'All systems', [...new Set(Object.keys(map).map(k => sysOf(k === 'Unknown' ? '' : k)))].sort())}${vsel('wshow', 'Ships and gear', ['Ships only', 'Gear only'])}${vsort('wsort', [['most', 'Most items first'], ['az', 'Place A–Z']], 'most')}</div>${vcount(keys.length, total, ['wsys', 'wshow', 'wq'], 'places')}`;
  $('#where').innerHTML = bar + (keys.length ? `<div class="loc">${keys.map(k => `<h2>${esc(k)}</h2>
    ${map[k].s.length ? `<p class="meta">${map[k].s.map(s => `<span class="chip">${esc(s.nick || s.name)}</span>`).join('')}</p>` : ''}
    ${map[k].g.length ? `<table class="stack"><thead><tr><th>Item</th><th>Type</th><th>Rarity</th><th class="n">Qty</th></tr></thead><tbody>${map[k].g.map(g => `<tr><td>${esc(g.name)}</td><td>${esc(g.type)}</td><td class="r r-${esc(g.rarity)}">${esc(g.rarity) || '—'}</td><td class="n">${esc(g.qty)}</td></tr>`).join('')}</tbody></table>` : ''}`).join('')}</div>` : `<div class="empty">${total ? 'Nothing matches.' : 'Nothing here yet.'}</div>`);
}

const priceNow = n => { const d = sdOf(n); return !d ? '—' : (d.price ? usd(d.price) : '—') + (d.buyable === false ? '<br><span class="note">not on sale</span>' : ''); };
const paintSplit = p => { const [n] = qn(p); const i = n.indexOf(' - '); return [n.slice(0, i).trim(), n.slice(i + 3).replace(/ (Paint|Skin)$/, '').trim()]; };
function rPledges() {
  if (!P) {
    const l = S.pl ? S.pl.ships : [];
    $('#pledges').innerHTML = l.length ? `<p class="note">From the pledge list you loaded, dated ${esc(S.pl.v)}.</p><h2 style="font-size:26px;margin:18px 0 8px">Ships (${l.length})</h2>
      <div class="scroll"><table class="stack"><thead><tr><th>Ship</th><th>Insurance</th><th>Pledge</th></tr></thead><tbody>${l.map(([n, ins, pk]) => `<tr><td data-l="Ship"><b>${esc(n)}</b></td><td data-l="Insurance">${esc(ins)}</td><td data-l="Pledge">${esc(pk)}</td></tr>`).join('')}</tbody></table></div>`
      : '<div class="empty">No pledges yet. Load your ship list on the Import &amp; backup tab.</div>';
    return;
  }
  const li = arr => `<ul class="comps">${arr.map(s => { const [n, q] = qn(s); return `<li><b>${esc(n)}</b><em>${q > 1 ? '×' + q : ''}</em></li>`; }).join('')}</ul>`;
  const byShip = {}; P.paints.forEach(p => { const [sh, nm] = paintSplit(p); const q = qn(p)[1]; (byShip[sh] ||= []).push(nm + (q > 1 ? ' ×' + q : '')); });
  const PS = S.pl ? S.pl.ships : P.ships.map(([n, m, ins, pk]) => [shipName(n, m), INS[ins], pk]);
  const flair = P.items.filter(s => !gearType(qn(s)[0]));
  const gearN = P.items.length - flair.length;
  const ccuTot = P.ccus.reduce((a, c) => a + c[3], 0);
  $('#pledges').innerHTML = `<p class="note">${S.pl && S.pl.v !== P.v ? `Ships are from your pledge list of ${esc(S.pl.v)}. Everything else on this tab was p` : 'P'}ulled from your RSI My Hangar on ${esc(P.v)}: ${P.count} pledges, $${P.value.toLocaleString(undefined, {minimumFractionDigits: 2})} total pledge value. Ships were added to Fleet and ${gearN} wearable/usable items to Armor &amp; weapons; set their locations as you check them in game.</p>
  <h2 style="font-size:26px;margin:18px 0 8px">Ships (${PS.length})</h2>
  <div class="scroll"><table class="stack"><thead><tr><th>Ship</th><th>Insurance</th><th>Pledge</th>${SD ? '<th class="n">RSI price now</th>' : ''}</tr></thead><tbody>${PS.map(([n, ins, pk]) => `<tr><td data-l="Ship">${pic(n, 'thumb')}<b>${esc(n)}</b></td><td data-l="Insurance">${esc(ins)}</td><td data-l="Pledge">${esc(pk)}</td>${SD ? `<td class="n" data-l="RSI price now">${priceNow(n)}</td>` : ''}</tr>`).join('')}</tbody></table></div>
  <h2 style="font-size:26px;margin:22px 0 8px">Upgrades / CCUs (${P.ccus.reduce((a, c) => a + c[2], 0)} · $${ccuTot})</h2>
  <div class="scroll"><table class="stack"><thead><tr><th>Upgrade</th><th>Edition</th><th class="n">Qty</th><th class="n">Value</th></tr></thead><tbody>${P.ccus.map(c => `<tr><td data-l="Upgrade"><b>${esc(c[0])}</b></td><td data-l="Edition">${esc(c[1])}</td><td class="n" data-l="Qty">${c[2]}</td><td class="n" data-l="Value">$${c[3]}</td></tr>`).join('')}</tbody></table></div>
  <h2 style="font-size:26px;margin:22px 0 8px">Paints (${P.paints.reduce((a, p) => a + qn(p)[1], 0)})</h2>
  <div class="grid">${Object.keys(byShip).sort().map(k => `<div class="card"><h3 style="font-size:20px">${esc(k)}</h3><div class="meta">${byShip[k].map(n => `<span class="chip">${esc(n)}</span>`).join('')}</div></div>`).join('')}</div>
  <div class="cols" style="margin-top:22px">
   <div><h2>Ship components &amp; modules</h2>${li(P.components)}</div>
   <div><h2>Hangars</h2>${li(P.hangars)}<h2 style="margin-top:18px">Games, names &amp; credits</h2>${li(P.other)}</div>
   <div><h2>Flair &amp; collectibles (${flair.length})</h2>${li(flair)}</div>
  </div>`;
}

let msg = null;
const msgBox = () => msg ? `<p class="syncmsg msg${msg.bad ? ' bad' : ''}" role="status">${esc(msg.text)}</p>` : '';
function rData() {
  $('#data').innerHTML = `${msgBox()}${shipMsg ? `<p class="syncmsg">${esc(shipMsg)}</p>` : ''}<div class="cols">
  <div><h2>Your pledged ships</h2><p class="note">${S.pl ? `Last updated ${esc(S.pl.v)}: ${S.pl.ships.length} ships. ` : ''}Export your hangar with the free HangarXPLOR browser extension on robertsspaceindustries.com, then choose its <b>shiplist.json</b> here. New ships are added and changed pledges updated. Nothing is deleted.</p>
  <div class="bar"><label class="filebtn">Choose shiplist.json<input type="file" accept=".json,application/json" class="syncFile"></label></div></div>
  <div><h2>Paste a list</h2><p class="note">One item per line. Add “ x3” at the end of a line for a quantity.</p>
  <textarea id="paste" aria-label="Ships or gear, one per line" placeholder="Drake Cutlass Black&#10;Origin 400i"></textarea>
  <div class="bar" style="margin-top:8px"><select id="pKind" aria-label="What is in the list"><option value="ship">These are ships</option><option value="gear">These are gear</option></select><select id="pLoc" aria-label="Where they are">${opts(allLocs(), '', 'No location yet')}</select><button class="pri" id="doPaste">Add</button></div></div>
  <div><h2>Save a backup</h2><p class="note">Saves your whole ledger to a file. The app also keeps its own daily backups on this PC.</p>
  <div class="bar"><button data-act="backup">Save a backup</button><button data-act="backups">Open the backups folder</button></div></div>
  <div><h2>Restore a backup</h2><p class="note">Replaces everything here with what's in the file. What you have now is backed up first.</p>
  <div class="bar"><label class="filebtn">Choose a backup<input type="file" accept=".json,application/json" id="restoreFile"></label></div></div></div>`;
}
function restoreFile(input) {
  const f = input.files && input.files[0]; input.value = ''; if (!f) return;
  f.text().then(async t => {
    let d; try { d = JSON.parse(t); } catch (e) { d = null; }
    if (!d || d.kind !== 'hangar-ledger-backup') { msg = {bad: true, text: 'That file is not a Hangar Ledger backup.'}; draw(); return; }
    clearTimeout(timer); ready = false;
    try { await hangar.api('restore', d); } catch (e) { ready = true; msg = {bad: true, text: 'Not restored: ' + e.message}; draw(); return; }
    try { localStorage.removeItem('hangarLedgerCache'); localStorage.removeItem('hangarLedgerShips'); } catch (e) {}
    location.reload();
  });
}
const TEL = {connected: ['Connected to the game', ''], waiting: ['Waiting for the game', ''], off: ['Not set up', ''], rejected: ['The game rejected the passphrase. Paste the current one below.', 'bad'], missing: ['This copy of the app can\'t read telemetry', 'bad']};
const LOGS = {watching: ['Following your game', ''], reading: ['Reading your game logs…', ''], starting: ['Starting…', ''], off: ['No game folder chosen', 'bad'], missing: ['Waiting for Game.log. It appears the first time the game runs.', ''], error: ['Tracking stopped. Save a problem report below, then restart the app.', 'bad']};
const stateOf = (m, k) => { const [t, c] = m[k] || [String(k), '']; return `<span class="state ${c}">${esc(t)}</span>`; };
const telHelp = `<ol class="note" style="font-size:14px;padding-left:20px"><li>In game, open <b>Options &gt; Comms, FOIP, VR &amp; Head Tracking</b>.</li><li>Set <b>Game Telemetry</b> to Yes. Leave Game Telemetry Actions off: this app never controls the game.</li><li>Click <b>Game Telemetry Passphrase</b> to copy it, then paste it here.</li></ol>`;
const telBox = has => `<div class="row"><input type="password" id="telPass" autocomplete="off" aria-label="Game Telemetry passphrase" placeholder="${has ? 'Saved. Paste a new one to replace it' : 'Paste the Game Telemetry passphrase'}"><button class="pri" data-act="tel">Save</button>${has ? '<button data-act="telOff">Turn off</button>' : ''}</div><p class="note" style="margin-top:8px">This is the game's own telemetry code, not your account password. It's kept encrypted for your Windows account and never leaves this PC.</p>`;
const folderBox = v => `<div class="row"><input type="text" id="gameFolder" aria-label="Star Citizen folder" value="${esc(v)}" placeholder="C:\\Program Files\\Roberts Space Industries\\StarCitizen\\LIVE"><button data-act="browse">Browse</button><button class="pri" data-act="folder">Use this folder</button></div>`;
const updText = u => ({checking: 'Checking…', downloading: 'Downloading version ' + esc(u.version) + '…', installing: 'Installing. Hangar Ledger will close and open again by itself.'}[u.state]) || [esc(u.text), u.version ? `<b>Version ${esc(u.version)} is available</b> (${esc(u.mb)} MB).` : ''].filter(Boolean).join(' ');
const updBtn = u => u.version && !['checking', 'downloading', 'installing'].includes(u.state) ? '<button class="pri" data-act="updNow">Update now</button>' : '';
async function updateNow() {
  await flush();      /* save the last edits first: the app closes and opens again */
  info = await hangar.api('update', {install: true}); draw(); updBar();
}
function updBar() {
  const u = info.update;
  if (u.state === 'downloading' || u.state === 'installing') { bar(u.state === 'downloading' ? `Downloading version ${u.version}…` : 'Installing the update. Hangar Ledger will close and open again by itself.'); return true; }
  if (u.version && F.updLater !== u.version) {
    bar(`${u.state === 'failed' && u.text ? u.text + ' ' : ''}Version ${u.version} is available.`, 'Update now', () => updateNow().catch(e => bar(e.message)));
    const b = document.createElement('button'); b.textContent = 'Later'; b.onclick = () => { setF('updLater', u.version); bar(''); };
    $('#deskBtn').style.marginLeft = 'auto'; $('#deskBtn').after(b); return true;
  }
  if (u.state === 'updated' && F.updSeen !== info.version) { bar(u.text, 'OK', () => { setF('updSeen', info.version); bar(''); }); return true; }
  return false;
}
function rSettings() {
  const s = info; if (!s) { $('#settings').innerHTML = '<p class="note">Loading…</p>'; return; }
  const k = s.tracker, keep = document.activeElement && ['gameFolder', 'telPass'].includes(document.activeElement.id);
  if (keep) return;      /* don't redraw while someone is typing */
  $('#settings').innerHTML = `<div class="set">${msgBox()}
  <div><h2>Star Citizen folder</h2><p>${stateOf(LOGS, k.log)}${k.build ? ` <span class="note">Game build ${esc(k.build)}</span>` : ''}</p>${folderBox(s.settings.folder)}</div>
  <div><h2>Game telemetry</h2><p>${stateOf(TEL, k.telemetry)}</p><p class="note">Optional. Gives exact locations when you leave a ship, and the guns fitted to ships you pilot.</p>${telHelp}${telBox(s.passphrase)}</div>
  <div><h2>Live dashboard and 3D ships</h2><p class="note">The Live tab shows flight, shields on a 3D model of your ship, quantum travel, components and vitals, straight from the game's telemetry. It fits wide and tall monitors. Press F11 for full screen.</p>
  <p>${s.models.count ? `${s.models.count} ship models in ${esc(s.models.folder)}` : `<span class="state bad">No ship models found</span> in ${esc(s.models.folder)}`}</p><p class="note">The models are made on this PC from your own game files. They're game artwork, so don't share them.</p>
  <div class="row"><button data-act="models">Choose the models folder</button></div></div>
  <div><h2>Screen scans</h2><p class="note">Some things aren't in the game's log, such as parts you've never changed. Press a key in game to read them off the screen: <b>Ctrl+Alt+F9</b> at an ASOP terminal for ship locations, <b>Ctrl+Alt+F10</b> on a tab of the mobiGlas Vehicle Loadout Manager for parts. A high second beep means it was read, a low one means try again. The game must run in Borderless or Windowed mode. Screenshots stay on this PC and are deleted after two weeks.</p>
  <label class="tick"><input type="checkbox" data-set="hotkeys"${s.settings.hotkeys ? ' checked' : ''}><span>Use the scan keys</span></label><button data-act="scans">Open the scans folder</button></div>
  <div><h2>Starting and closing</h2><label class="tick"><input type="checkbox" data-set="startup"${s.startup ? ' checked' : ''}><span>Start with Windows, in the background</span></label>
  <label class="tick"><input type="checkbox" data-set="xQuits"${s.settings.xQuits ? ' checked' : ''}><span>Quit completely when I click X</span></label>
  <label class="tick"><input type="checkbox" data-set="minHides"${s.settings.minHides ? ' checked' : ''}><span>Hide next to the clock when I click _ (minimize)</span></label>
  <p class="note">${s.settings.xQuits ? 'Clicking X stops tracking and the scan keys until you open the app again.' : 'Clicking X closes the window, and tracking keeps going.'} The icon next to the clock opens the window again or quits.</p><button data-act="quit">Quit Hangar Ledger</button></div>
  <div><h2>Updates</h2><p>You have version ${esc(s.version)}. ${updText(s.update)}</p>
  <div class="row" style="margin-bottom:10px">${updBtn(s.update)}${['downloading', 'installing', 'checking'].includes(s.update.state) ? '' : '<button data-act="updCheck">Check for updates</button>'}</div>
  <label class="tick"><input type="checkbox" data-set="updates"${s.settings.updates ? ' checked' : ''}><span>Check once a day</span></label>
  <p class="note">Updates come from GitHub. The check doesn't send your ledger or game data. Like any website, GitHub sees your internet address. Nothing is installed until you click Update now.</p></div>
  <div><h2>Your data</h2><p class="note">Everything stays in ${esc(s.data)}. Your ledger and game data are never sent anywhere, and there are no accounts, ads or tracking. The only thing the app uses the internet for is updates. Uninstalling asks whether to delete it.</p><div class="row"><button data-act="data">Open the data folder</button><button data-act="reset">${resetting ? 'Click again to erase everything' : 'Erase my ledger'}</button></div></div>
  <div><h2>Problem report</h2><p class="note">Saves a text file with the app's log and your game folder. Your player name, Windows user name and ledger are left out. Read it before you share it.</p><div class="row" style="margin-bottom:10px"><button data-act="report">Save a problem report</button></div><pre class="logbox" tabindex="0">${esc(s.lines.join('\n'))}</pre></div>
  <div><h2>About</h2><p class="note">Hangar Ledger ${esc(s.version)}. A free fan project for Star Citizen. This project is unofficial and independent. It is neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games. Star Citizen, Roberts Space Industries and Cloud Imperium are trademarks of their owners.</p>
  <p class="note">Ship, gear and location reference data comes from the Star Citizen Wiki (starcitizen.tools), CC BY-SA 4.0, shortened and reformatted. Item names belong to Cloud Imperium Games. Telemetry uses the Star Citizen SDK under the Star Citizen Developer Terms.</p>
  <p class="note"><a href="licenses/README.txt" target="_blank" style="color:var(--teal)">Licenses and notices</a></p></div></div>`;
}
let step = 0, installs = null, looking = false, resetting = false;
function drawSetup() {
  document.body.classList.add('insetup'); $('#deskBar').hidden = true;
  document.querySelectorAll('main > section').forEach(x => x.hidden = x.id !== 'fleet');
  if (installs === null && !looking) { looking = true; hangar.api('installs').catch(() => []).then(l => { installs = l; if (!info.settings.setup) draw(); }); }
  /* a redraw must never lose what someone is typing */
  const typed = ['gameFolder', 'telPass'].map(id => [id, ($('#' + id) || {}).value || '']), at = document.activeElement && document.activeElement.id, chosen = (document.querySelector('[name=inst]:checked') || {}).value, wasOpen = !!document.querySelector('.setup details[open]');
  const f = info.settings.folder, foot = (next, label, back = true) => `<div class="foot">${back ? '<button data-act="back">Back</button>' : '<span></span>'}<button class="pri" data-act="${next}">${label}</button></div>`;
  const pages = [
    () => `<h1>Welcome to Hangar Ledger</h1><p>It keeps track of your Star Citizen ships, loadouts and gear, and where you left them, while you play.</p>
      <div><h2>What it does</h2><ul><li>Reads the log Star Citizen writes, and the game's telemetry if you turn it on.</li><li>Takes a screenshot only when you press a scan key.</li><li>Never changes game files, reads the game's memory or sends commands to the game.</li></ul></div>
      <div><h2>What it can't do</h2><ul><li>See things already in storage until you wear, buy or move them.</li><li>Tell a rental from a ship you own. It asks you.</li><li>Promise to keep working after a game patch. It's been tested with the game in English only.</li></ul></div>
      <div><h2>Your data</h2><ul><li>It stays on this PC until you delete it. Your ledger and game data are never sent anywhere.</li><li>Once a day the app asks GitHub if there's a newer version. You can turn that off in Settings.</li></ul></div>
      <p class="note">Hangar Ledger is unofficial and independent. It is neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games, and Cloud Imperium hasn't reviewed it. Use it at your own risk.</p>${foot('next', 'Continue', false)}`,
    () => { const list = [...(installs || []).map(x => x.path), ...(f && !(installs || []).some(x => x.path === f) ? [f] : [])], pick = chosen && list.includes(chosen) && !msg ? chosen : f || list[0];
      const own = `<div class="row"><input type="text" id="gameFolder" aria-label="Star Citizen folder" placeholder="C:\\Program Files\\Roberts Space Industries\\StarCitizen\\LIVE"><button data-act="browse">Browse</button></div>`;
      return `<h2>Connect to your game</h2><div><h3>Star Citizen folder</h3>${list.length ? `<div class="pickone">${list.map(x => `<label><input type="radio" name="inst" value="${esc(x)}"${x === pick ? ' checked' : ''}>${esc(x)}</label>`).join('')}</div><details${wasOpen ? ' open' : ''}><summary class="note">It's somewhere else</summary>${own}</details>` : installs === null ? '<p class="note">Looking for the game…</p>' : `<p class="note">The game wasn't found by itself. Choose the LIVE folder, the one with Game.log inside.</p>${own}`}</div>
      <div><h3>Game telemetry (optional)</h3>${info.passphrase ? '<p><span class="state">Passphrase saved.</span> It connects when the game is running.</p>' : `<p class="note">Makes ship locations much more reliable. You can add it later in Settings.</p>${telHelp}<input type="password" id="telPass" autocomplete="off" aria-label="Game Telemetry passphrase" placeholder="Paste the Game Telemetry passphrase"><p class="note" style="margin-top:8px">This is the game's own telemetry code, not your account password. It's kept encrypted for your Windows account and never leaves this PC.</p>`}</div>${foot('connect', 'Save and continue')}`; },
    () => `<h2>Bring in your ships</h2><p>Export your hangar with the free HangarXPLOR browser extension, then choose its <b>shiplist.json</b>. If you have a Hangar Ledger backup, restore that instead.</p>
      <div class="row"><label class="filebtn">Choose shiplist.json<input type="file" accept=".json,application/json" class="syncFile"></label><label class="filebtn">Restore a backup<input type="file" accept=".json,application/json" id="restoreFile"></label></div>${shipMsg ? `<p class="syncmsg">${esc(shipMsg)}</p>` : ''}<p class="note">You can skip this. Ships you fly will be offered as you play.</p>${foot('finish', 'Finish')}`];
  $('#fleet').innerHTML = `<div class="setup"><p class="note" style="margin:0">Step ${step + 1} of ${pages.length}</p>${msgBox()}${pages[step]()}</div>`;
  typed.forEach(([id, v]) => { const x = $('#' + id); if (x) { x.value = v; if (at === id) x.focus(); } });
}
const draw = () => render();
const download = path => { const a = document.createElement('a'); a.href = '/api/' + path; a.download = ''; document.body.append(a); a.click(); a.remove(); };
async function act(what, el) {
  const A = hangar.api; msg = null; if (document.activeElement) document.activeElement.blur();
  if (what === 'models') { const d = await A('browse', {title: 'Choose the folder with the 3D ship models'}); if (d.path) { info = await A('settings', {models: d.path}); models.clear(); msg = {text: 'Using ' + info.models.folder + '.'}; } draw(); return; }
  if (what === 'backup' || what === 'report') { if (what === 'backup') await flush(); download(what); return; }
  if (['data', 'scans', 'backups'].includes(what)) { await A('open', {what}); return; }
  if (what === 'browse') { const d = await A('browse', {}); if (d.path) { if ($('#gameFolder')) $('#gameFolder').value = ''; info = await A('settings', {folder: d.path}); msg = {text: 'Using ' + info.settings.folder + '.'}; } draw(); return; }
  if (what === 'folder') { info = await A('settings', {folder: $('#gameFolder').value}); msg = {text: info.settings.folder ? 'Using ' + info.settings.folder + '.' : 'No game folder chosen, so nothing is tracked.'}; draw(); return; }
  if (what === 'connect') {
    const x = document.querySelector('[name=inst]:checked'), own = $('#gameFolder') ? $('#gameFolder').value.trim() : '', pass = $('#telPass') ? $('#telPass').value.trim() : '';
    info = await A('settings', {folder: own || (x ? x.value : '')});
    if (pass) info = await A('telemetry', {passphrase: pass});
    step++; draw(); return;
  }
  if (what === 'tel') { const v = $('#telPass').value.trim(); if (!v) { msg = {bad: true, text: 'Paste the passphrase first.'}; draw(); return; } $('#telPass').value = ''; info = await A('telemetry', {passphrase: v}); msg = {text: 'Saved. It connects when the game is running.'}; draw(); return; }
  if (what === 'telOff') { info = await A('telemetry', {}); msg = {text: 'Game telemetry is off.'}; draw(); return; }
  if (what === 'next' || what === 'back') { step += what === 'next' ? 1 : -1; draw(); return; }
  if (what === 'finish') { info = await A('settings', {setup: true}); shipMsg = ''; document.body.classList.remove('insetup'); tab = 'fleet'; render(); return; }
  if (what === 'set') { info = await A('settings', {[el.dataset.set]: el.checked}); draw(); return; }
  if (what === 'updCheck') { info = {...info, update: {...info.update, state: 'checking'}}; draw(); info = await A('update', {}); draw(); return; }
  if (what === 'updNow') { await updateNow(); return; }
  if (what === 'reset') { if (!resetting) { resetting = true; draw(); setTimeout(() => { resetting = false; draw(); }, 6000); return; } clearTimeout(timer); ready = false; await A('reset', {}); try { localStorage.removeItem('hangarLedgerCache'); localStorage.removeItem('hangarLedgerShips'); } catch (e) {} location.reload(); return; }
  if (what === 'quit') { await flush(); await A('quit', {}); gone = true; bar('Hangar Ledger has quit. Open it again from the Start menu.'); }
}

function fieldsShip(s) {
  return `<h2>${s.id ? 'Edit ship' : 'Add ship'}</h2>
  <div class="f2"><label>Ship<input name="name" list="shipList" required value="${esc(s.name)}"></label><label>Nickname<input name="nick" value="${esc(s.nick)}"></label>
  <label>Location<input name="loc" list="shipLocList" value="${esc(s.loc)}"></label><label>Source<select name="source">${opts(['Pledge', 'aUEC', 'Loaner', 'Gift', 'Event reward'], s.source)}</select></label>
  <label>Livery<input name="livery" list="livList" value="${esc(s.livery || 'Stock')}" placeholder="Stock"></label><label>Notes<input name="notes" value="${esc(s.notes)}"></label></div>
  <h3 style="font-size:20px">Components</h3><div id="crows" style="display:grid;gap:6px">${s.comps.map(crow).join('')}</div>
  <div class="bar"><button type="button" id="addComp">Add component</button><button type="button" id="stockAll">Mark all stock</button></div>
  <div class="dact">${s.id ? '<button type="button" class="del" id="delIt">Delete ship</button>' : ''}<button type="button" value="cancel" id="cancel">Cancel</button><button class="pri" value="ok">Save</button></div>`;
}
const crow = c => `<div class="crow"><select name="slot">${opts(SLOTS, c.slot)}</select><input name="item" placeholder="Item name" value="${esc(c.item)}"><input name="grade" placeholder="Grade" value="${esc(c.grade)}"><select name="stock" aria-label="Stock or upgraded">${[['1', 'Stock', c.stock === true], ['0', 'Upgraded', c.stock === false], ['', 'Not sure', c.stock == null]].map(([v, l, on]) => `<option value="${v}"${on ? ' selected' : ''}>${l}</option>`).join('')}</select><button type="button" class="rm" aria-label="Remove component">✕</button></div>`;

function fieldsGear(g) {
  return `<h2>${g.id ? 'Edit item' : 'Add item'}</h2>
  <div class="f2"><label>Item<input name="name" list="gearList" required value="${esc(g.name)}"></label><label>Type<select name="type">${opts(GTYPES, g.type)}</select></label>
  <label>Rarity<select name="rarity">${opts(RAR, g.rarity, 'Unknown')}</select></label><label>Quantity<input name="qty" type="number" min="1" value="${esc(g.qty || 1)}"></label>
  <label>Location<input name="loc" list="locList" value="${esc(g.loc)}"></label><label>Notes<input name="notes" value="${esc(g.notes)}"></label>
  ${g.id && g.code ? `<label>Already in your ledger as<select name="same"><option value="">Not a duplicate</option>${S.gear.filter(x => x.id !== g.id && !x.code).sort((a, b) => (b.type === g.type) - (a.type === g.type) || a.name.localeCompare(b.name)).map(x => `<option value="${esc(x.id)}">${esc(x.name)}</option>`).join('')}</select></label>` : ''}</div>
  <div class="dact">${g.id ? '<button type="button" class="del" id="delIt">Delete item</button>' : ''}<button type="button" id="cancel">Cancel</button><button class="pri" value="ok">Save</button></div>`;
}

function enhanceCombos(root) {
  root.querySelectorAll('input[list]').forEach(inp => {
    const dl = document.getElementById(inp.getAttribute('list'));
    const all = dl ? [...dl.options].map(o => ({v: o.value, l: o.label && o.label !== o.value ? o.label : ''})) : [];
    inp.removeAttribute('list'); inp.setAttribute('autocomplete', 'off');
    const wrap = document.createElement('div'); wrap.className = 'combo';
    inp.replaceWith(wrap); wrap.append(inp);
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'cbtn'; btn.setAttribute('aria-label', 'Show options'); btn.textContent = '▾';
    const menu = document.createElement('div'); menu.className = 'cmenu'; menu.hidden = true;
    wrap.append(btn, menu);
    const show = filter => {
      const q = filter ? inp.value.toLowerCase() : '';
      const list = all.filter(o => !q || (o.v + ' ' + o.l).toLowerCase().includes(q)).slice(0, 200);
      menu.innerHTML = list.length ? list.map(o => `<button type="button" class="copt" data-v="${esc(o.v)}">${esc(o.v)}${o.l ? `<em class="cctx">${esc(o.l)}</em>` : ''}</button>`).join('') : '<div class="cnone">No suggestions; type your own</div>';
      menu.hidden = false;
    };
    btn.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); if (menu.hidden) { show(false); inp.focus(); } else menu.hidden = true; });
    inp.addEventListener('input', () => show(true));
    inp.addEventListener('keydown', e => { if (e.key === 'Escape' && !menu.hidden) { e.preventDefault(); menu.hidden = true; } });
    inp.addEventListener('blur', () => setTimeout(() => { if (!wrap.contains(document.activeElement)) menu.hidden = true; }, 150));
    menu.addEventListener('mousedown', e => e.preventDefault());
    menu.addEventListener('click', e => { e.preventDefault(); const o = e.target.closest('.copt'); if (o) { inp.value = o.dataset.v; menu.hidden = true; inp.focus(); } });
  });
}

let editing = null;
function openDlg(kind, obj) {
  editing = {kind, obj};
  if (kind === 'ship' && P) { const nm = (obj.name || '').toLowerCase(); $('#livList').innerHTML = ['Stock', ...P.paints.map(paintSplit).filter(([sh]) => nm.includes(sh.toLowerCase())).map(x => x[1])].map(v => `<option value="${esc(v)}">`).join(''); }
  $('#dform').innerHTML = kind === 'ship' ? fieldsShip(obj) : fieldsGear(obj);
  enhanceCombos($('#dform'));
  $('#dlg').showModal();
}
$('#dform').addEventListener('click', e => {
  const t = e.target;
  if (t.id === 'cancel') $('#dlg').close();
  if (t.id === 'addComp') $('#crows').insertAdjacentHTML('beforeend', crow({slot: 'Weapon', item: '', grade: '', stock: true}));
  if (t.id === 'stockAll') document.querySelectorAll('#crows [name=stock]').forEach(c => c.value = '1');
  if (t.classList.contains('rm')) t.closest('.crow').remove();
  if (t.id === 'delIt') {
    if (t.dataset.sure) { const k = editing.kind === 'ship' ? 'ships' : 'gear'; if (k === 'gear' && editing.obj.code) S.gearNo = [...new Set([...(S.gearNo || []), editing.obj.code])].slice(-300); S[k] = S[k].filter(x => x.id !== editing.obj.id); $('#dlg').close(); save(); }
    else { t.dataset.sure = 1; t.textContent = 'Tap again to delete'; }
  }
});
$('#dform').addEventListener('submit', e => {
  e.preventDefault();
  const f = new FormData($('#dform')), o = (editing.kind === 'ship' ? S.ships : S.gear).find(x => editing.obj.id && x.id === editing.obj.id) || editing.obj;
  if (editing.kind === 'ship') {
    Object.assign(o, {name: f.get('name').trim(), nick: f.get('nick').trim(), loc: f.get('loc').trim(), source: f.get('source'), livery: f.get('livery').trim() || 'Stock', notes: f.get('notes').trim()});
    o.comps = [...document.querySelectorAll('#crows .crow')].map(r => ({slot: r.querySelector('[name=slot]').value, item: r.querySelector('[name=item]').value.trim(), grade: r.querySelector('[name=grade]').value.trim(), stock: ({1: true, 0: false})[r.querySelector('[name=stock]').value] ?? null}));
    if (!o.id) { o.id = uid(); S.ships.push(o); }
  } else {
    Object.assign(o, {name: f.get('name').trim(), type: f.get('type'), rarity: f.get('rarity'), qty: Math.max(1, +f.get('qty') || 1), loc: f.get('loc').trim(), notes: f.get('notes').trim()});
    if (!o.id && f.get('type') === 'Armor - Core') { const x = refGear(o.name); const t = x && refGearType(x); if (t) o.type = t; }
    if (!o.id) { o.id = uid(); S.gear.push(o); }
    const same = f.get('same') && S.gear.find(x => x.id === f.get('same'));
    if (same) { same.code = o.code; if (o.loc) same.loc = o.loc; S.gear = S.gear.filter(x => x !== o); }
  }
  $('#dlg').close(); save();
});

document.addEventListener('click', e => {
  const t = e.target.closest('button'); if (!t) return;
  if (t.dataset.tab) { tab = t.dataset.tab; setF('tab', tab); render(); }
  if (t.classList.contains('vclear')) { t.dataset.keys.split(',').forEach(k => setF(k, '')); render(); return; }
  if (t.dataset.inAdd) { const x = inboxOf(t.dataset.inAdd), p = document.querySelector(`[data-in-pick="${CSS.escape(t.dataset.inAdd)}"]`); if (x && acceptInbox(x, p ? p.value : '')) { if (S.inbox && !S.inbox.length) delete S.inbox; save(); } else if (p) p.focus(); return; }
  if (t.dataset.inNo) { const x = inboxOf(t.dataset.inNo); if (x) { skipInbox(x); save(); } return; }
  if (t.id === 'revApply' || t.id === 'revApplyTop') applyReview();
  if ((t.id === 'revAll' || t.id === 'revNone') && S.review) { S.review.items.forEach(it => { if (canTick(it)) { it.ok = t.id === 'revAll'; it.touched = true; } }); save(); }
  if (t.id === 'revDismiss') { closeReview(); save(); }
  const own = x => S.ships.push({id: uid(), name: x.name, nick: '', source: 'aUEC', loc: x.loc, livery: 'Stock', notes: '', comps: [], eid: x.eid, seen: x.seen});
  if (t.dataset.pendAll !== undefined) { (S.pending || []).forEach(own); S.pending = []; save(); recheck(); return; }
  if (t.dataset.pendAdd !== undefined) { const x = S.pending.splice(+t.dataset.pendAdd, 1)[0]; if (x) own(x); save(); recheck(); }
  if (t.dataset.pendNo !== undefined) { const x = S.pending.splice(+t.dataset.pendNo, 1)[0]; if (x) S.ignored = [...(S.ignored || []), x.code]; save(); }
  if (t.id === 'addShip') openDlg('ship', {name: '', nick: '', loc: '', source: 'Pledge', livery: 'Stock', notes: '', comps: [{slot: 'Power plant', item: 'Stock', grade: '', stock: true}, {slot: 'Cooler', item: 'Stock', grade: '', stock: true}, {slot: 'Shield', item: 'Stock', grade: '', stock: true}, {slot: 'Quantum drive', item: 'Stock', grade: '', stock: true}]});
  if (t.id === 'addGear') openDlg('gear', {name: '', type: 'Armor - Core', rarity: 'Common', qty: 1, loc: '', notes: ''});
  if (t.dataset.editShip) openDlg('ship', S.ships.find(s => s.id === t.dataset.editShip));
  if (t.dataset.editGear) openDlg('gear', S.gear.find(g => g.id === t.dataset.editGear));
  if (t.id === 'doPaste') {
    const lines = $('#paste').value.split('\n').map(l => l.trim()).filter(l => l.length > 2), loc = $('#pLoc').value, gear = $('#pKind').value === 'gear';
    if (!lines.length) { $('#paste').focus(); return; }
    lines.forEach(l => {
      if (gear) { const [n, q] = qn(l), x = refGear(n); S.gear.push({id: uid(), name: n, type: gearType(n) || (x && refGearType(x)) || 'Other', rarity: '', qty: q, loc, notes: ''}); return; }
      const names = shipNames(), k = norm(l), m = names.find(s => norm(s) === k) || names.find(s => norm(s.split(' ').slice(1).join(' ')) === k) || l;
      S.ships.push({id: uid(), name: m, nick: '', source: 'Pledge', loc, livery: 'Stock', notes: '', comps: []});
    });
    tab = gear ? 'gear' : 'fleet'; save(); recheck();
  }
  if (t.classList.contains('vmore')) { const on = !F.more; setF('more', on); if (!on) SPECF.forEach(k => setF(k, '')); render(); return; }
  if (t.dataset.act) act(t.dataset.act, t).catch(er => { msg = {bad: true, text: er.message || String(er)}; render(); });
});
document.addEventListener('input', e => {
  const id = e.target.id, v = e.target.value;
  if (id === 'fq') { fq = v; rFleet(); refocus('fq'); }
  if (id === 'gq') { gq = v; rGear(); refocus('gq'); }
  if (id === 'wq') { setF('wq', v); rWhere(); refocus('wq'); }
});
document.addEventListener('change', e => {
  if (e.target.classList.contains('vf')) { setF(e.target.dataset.k, e.target.value); render(); return; }
  if (e.target.classList.contains('syncFile')) { syncFile(e.target); return; }
  if (e.target.id === 'revStock' && S.review) { S.review.useList = e.target.checked; queue(1500); return; }
  if (e.target.classList.contains('revchk') && S.review) { const it = S.review.items[+e.target.dataset.i]; if (it) { it.ok = e.target.checked; it.touched = true; $('#revCount').textContent = revCount(); cacheLocal(); queue(1500); } return; }
  if (e.target.classList.contains('revmap') && S.review) { const it = S.review.items[+e.target.dataset.i], s = S.ships.find(x => x.id === e.target.value); if (it) { if (s) Object.assign(it, {k: 'loc', mapped: true, id: s.id, name: s.nick || s.name, from: s.loc || '', ok: true}); else Object.assign(it, {k: 'new', mapped: false, id: '', name: it.model, ok: false}); render(); } return; }
  if (e.target.classList.contains('revship') && S.review) { const it = S.review.items[+e.target.dataset.i], s = S.ships.find(x => x.id === e.target.value); if (!it) return;
    if (it.k === 'comps' && (!it.id || it.free)) { const v = e.target.value; Object.assign(it, {free: true, id: v === '+new' ? v : s ? s.id : '', name: s ? s.nick || s.name : it.model || 'Ship name not read', ok: !!v}); cacheLocal(); queue(1500); render(); return; }
    if (s) { it.id = s.id; it.name = s.nick || s.name; it.from = s.loc || ''; } return; }
  if (e.target.id === 'restoreFile') { restoreFile(e.target); return; }
  if (e.target.dataset.set) { act('set', e.target).catch(er => { msg = {bad: true, text: er.message}; render(); }); return; }
  const id = e.target.id, v = e.target.value;
  if (id === 'floc') { floc = v; rFleet(); }
  if (id === 'gtype') { gtype = v; rGear(); } if (id === 'grar') { grar = v; rGear(); } if (id === 'gloc') { gloc = v; rGear(); }
});
function refocus(id) { const el = $('#' + id); el.focus(); el.setSelectionRange(el.value.length, el.value.length); }

/* ---------- purchases, worn gear and loadout changes from Game.log ---------- */
const gearByCode = (code, name) => {
  const c = S.gear.filter(g => g.code === code); if (c.length) return c[0];
  const a = norm(name), ex = S.gear.filter(g => norm(g.name) === a); if (ex.length) return ex.length === 1 ? ex[0] : null;
  const near = a.length > 10 ? S.gear.filter(g => { const n = norm(g.name); return n.length > 10 && (n.endsWith(a) || a.endsWith(n)); }) : [];
  return near.length === 1 ? near[0] : null;
};
const typeOf = it => it.kind === 'part' ? 'Ship component' : /_gren_/.test(it.code) ? 'Consumable' : /helmet/i.test(it.code) ? 'Armor - Helmet' : gearType(it.name) || (/_optics_/.test(it.code) ? 'Attachment' : /_medgun/.test(it.code) ? 'Tool / gadget' : 'Other');
const inboxOf = id => (S.inbox || []).find(x => x.id === id);
const dropInbox = id => { S.inbox = (S.inbox || []).filter(x => x.id !== id); };
const knownShip = eid => S.ships.find(s => s.id === (S.eids || {})[eid]) || S.ships.find(s => s.eid && s.eid === eid);
function shipFor(f) {
  const byId = knownShip(f.eid); if (byId) return byId;
  const ok = s => !s.since || s.since <= f.t;
  if (!f.ship) {      /* the log gives only a number, but a paint or part can name the model: "Idris Sharktooth" */
    const words = [...f.on, ...f.off].flatMap(p => p.slot === 'Livery' ? [p.name.split(' ')[0]] : p.code.split('_').slice(2)).map(norm).filter(w => w.length > 3 && /[a-z]{3}/.test(w));
    for (const w of new Set(words)) { const c = S.ships.filter(s => ok(s) && norm(s.name.split(' ').slice(1).join(' ')).includes(w)); if (c.length === 1) return c[0]; }
    return null;
  }
  const ex = S.ships.filter(s => ok(s) && norm(s.name) === norm(f.ship)), c = ex.length ? ex : shipCands(f.ship).filter(ok);
  return c.length === 1 ? c[0] : null;
}
function liveryName(s, n) {      /* "MOLE Dolivine" -> "Dolivine" */
  const opts = P ? P.paints.map(paintSplit).filter(([sh]) => s.name.toLowerCase().includes(sh.toLowerCase())).map(x => x[1]) : [];
  return opts.find(o => norm(n).endsWith(norm(o))) || n.split(' ').filter(w => { const k = norm(w); return !k || (k.length > 2 ? !norm(s.name).includes(k) : !s.name.split(' ').some(y => norm(y) === k)); }).join(' ') || n;
}
/* The game log calls every gun a Weapon; a scan tells turret guns apart. Same for missiles and their racks. */
const FAMILY = [['Weapon', 'Turret weapon', 'Turret'], ['Missile rack', 'Missile']];
const sameKind = (a, b) => a === b || FAMILY.some(f => f.includes(a) && f.includes(b));
function swapParts(comps, off, on) {
  const l = [...comps], free = [];
  off.forEach(p => {
    const find = t => l.findIndex(c => c && t(c));
    let i = find(c => c.slot === p.slot && samePart(c.item, p.name));
    if (i < 0) i = find(c => sameKind(c.slot, p.slot) && samePart(c.item, p.name));
    if (i < 0) i = find(c => norm(c.item) === norm(p.name));
    if (i >= 0) { free.push({i, slot: l[i].slot}); l[i] = null; }
  });
  /* the new part goes where the old one was, and keeps its slot name */
  on.forEach(c => { const k = free.findIndex(x => sameKind(x.slot, c.slot)); if (k < 0) l.push(c); else { const x = free.splice(k, 1)[0]; l[x.i] = {...c, slot: x.slot}; } });
  return l.filter(Boolean);
}
const newParts = (s, on) => on.map(p => ({slot: SLOTS.includes(p.slot) ? p.slot : 'Other', item: p.name, grade: p.grade || '', stock: sdStock(s.name).some(x => sameKind(x.slot, p.slot) && samePart(x.item, p.name))}));
/* Up to 0.1.9 a swapped turret gun was added without the old one coming off. Put the last swap on each ship right, once. */
function repairSwaps(fits) {
  if (S.swapFix) return; S.swapFix = 1;
  S.ships.forEach(s => {
    const f = fits.find(x => x.eid && x.eid === s.eid && x.t === s.compsT); if (!f || !(S.gameDone || []).includes(f.id)) return;
    const off = f.off.filter(p => p.slot !== 'Livery'), on = f.on.filter(p => p.slot !== 'Livery'), l = [...(s.comps || [])];
    const missed = off.filter(p => !l.some(c => c.slot === p.slot && samePart(c.item, p.name)) && l.some(c => sameKind(c.slot, p.slot) && samePart(c.item, p.name)));
    if (!missed.length || missed.length !== off.length) return;
    for (const p of on) { const i = l.findLastIndex(c => c.slot === p.slot && norm(c.item) === norm(p.name)); if (i < 0) return; l.splice(i, 1); }
    s.comps = swapParts(l, off, newParts(s, on));
  });
}
function applyFit(s, f) {
  const paint = f.on.find(p => p.slot === 'Livery'), off = f.off.filter(p => p.slot !== 'Livery'), on = f.on.filter(p => p.slot !== 'Livery');
  if (!s.livT || f.t > s.livT) { if (paint) { s.livery = liveryName(s, paint.name); s.livT = f.t; } else if (f.off.some(p => p.slot === 'Livery')) { s.livery = 'Stock'; s.livT = f.t; } }
  if ((off.length || on.length) && (!s.compsT || f.t > s.compsT)) {
    s.comps = swapParts(s.comps || [], off, newParts(s, on));
    s.compsT = f.t;
  }
}
/* Changes that waited to learn which ship they were for. The ship may have newer changes by now, so these are fitted in underneath. */
let lastFits = [];
function applyWaiting(s, q) {
  dropInbox(q.id);
  q.fits.map(f => lastFits.find(x => x.id === f.id) || f).sort((a, b) => a.t.localeCompare(b.t)).forEach(f => {
    const late = s.compsT && f.t <= s.compsT, same = (c, p) => sameKind(c.slot, p.slot) && samePart(c.item, p.name);
    applyFit(s, f);
    const off = f.off.filter(p => p.slot !== 'Livery'), on = f.on.filter(p => p.slot !== 'Livery');
    if (!late || !(off.length || on.length)) return;
    /* a part this put on that a newer change took off again */
    lastFits.filter(x => x.eid === f.eid && x.t > f.t && x.t <= s.compsT && !q.fits.some(y => y.id === x.id) && (S.gameDone || []).includes(x.id))
      .forEach(x => x.off.forEach(p => { const i = on.findIndex(o => o.slot === p.slot && o.code === p.code); if (i >= 0) on.splice(i, 1); }));
    const have = [...(s.comps || [])], need = on.filter(p => { const i = have.findIndex(c => same(c, p)); if (i >= 0) have.splice(i, 1); return i < 0; });
    if (on.length && !need.length) return;      /* a newer scan already shows it */
    s.comps = swapParts(s.comps || [], off, newParts(s, need));
  });
}
function fromGame(d) {
  const done = new Set(S.gameDone || []), news = [], list = v => Array.isArray(v) ? v.filter(x => x && typeof x === 'object') : [];
  const part = p => ({code: String(p.code || ''), name: String(p.name || p.code || ''), slot: String(p.slot || 'Other'), size: String(p.size || ''), grade: String(p.grade || '')});
  S.inbox = (S.inbox || []).filter(x => x.kind === 'fit');
  /* purchases and loadout saves in the order they happened */
  const buys = list(d.buys).map(b => ({...part(b), id: String(b.id || ''), kind: b.kind === 'part' ? 'part' : 'gear', t: String(b.t || ''), qty: Math.max(1, +b.qty || 1), price: +b.price || 0, shop: String(b.shop || ''), loc: b.loc ? fixLoc(String(b.loc)) : ''}));
  const fits = list(d.fits).map(f => ({id: String(f.id || ''), t: String(f.t || ''), eid: String(f.eid || ''), ship: f.ship ? String(f.ship) : '', loc: f.loc ? fixLoc(String(f.loc)) : '', on: list(f.on).map(part), off: list(f.off).map(part)}));
  repairSwaps(fits); lastFits = fits;
  /* parts saved under the game's code, from before their name was known */
  const raw = new Map([...buys, ...fits.flatMap(f => [...f.on, ...f.off])].filter(p => p.code).map(p => [p.code.replace(/_SCItem$/i, '').replace(/_/g, ' '), p.name]));
  S.gear.forEach(g => { if (raw.has(g.name)) g.name = raw.get(g.name); }); S.ships.forEach(s => (s.comps || []).forEach(c => { if (raw.has(c.item)) c.item = raw.get(c.item); }));
  S.inbox.slice().forEach(q => { const s = knownShip(q.eid); if (s) applyWaiting(s, q); });
  [...buys, ...fits].filter(x => x.id && !done.has(x.id)).sort((a, b) => a.t.localeCompare(b.t)).forEach(x => {
    news.push(x.id);
    if (x.kind) { addItem(x); return; }
    x.off.filter(p => p.slot !== 'Livery').forEach(p => addItem({...p, kind: 'part', t: x.t, qty: 1, price: 0, loc: x.loc}));
    x.on.filter(p => p.slot !== 'Livery').forEach(p => { const g = S.gear.find(y => y.code === p.code && y.type === 'Ship component'); if (!g) return; if ((+g.qty || 1) > 1) g.qty = +g.qty - 1; else S.gear = S.gear.filter(y => y !== g); });
    const s = shipFor(x); if (s) { if (x.eid && s.eid !== x.eid) S.eids = {...(S.eids || {}), [x.eid]: s.id}; const q = inboxOf('ship-' + x.eid); if (q) applyWaiting(s, q); applyFit(s, x); return; }
    const id = 'ship-' + x.eid, q = inboxOf(id); if (q) { q.fits.push(x); q.t = x.t; if (x.ship) q.ship = x.ship; } else S.inbox.push({id, kind: 'fit', eid: x.eid, ship: x.ship, t: x.t, fits: [x]});
  });
  const from = S.gearT || '';
  list(d.gear).filter(g => g.code && String(g.t || '') > from).sort((a, b) => String(a.t).localeCompare(String(b.t))).forEach(g => {
    const code = String(g.code), name = String(g.name || code), loc = g.loc ? fixLoc(String(g.loc)) : '', have = gearByCode(code, name);
    S.gearT = String(g.t);
    if (g.part) { loosePart({...part(g), kind: 'part', t: String(g.t), qty: Math.max(1, +g.n || 1), price: 0, loc}); return; }
    if (!loc) { if (have && have.loc === 'On person') have.loc = ''; return; }
    if (have) { if ((+have.qty || 1) === 1) { have.loc = loc; have.code = code; } return; }
    if (!(S.gearNo || []).includes(code)) addItem({kind: 'gear', code, name, t: String(g.t), qty: 1, price: 0, loc});
  });
  /* things you carried that the log has since lost sight of: still yours, place unknown */
  list(d.gear).filter(g => g.code && !g.loc && !g.part && !(S.gearNo || []).includes(String(g.code))).forEach(g => {
    const code = String(g.code), name = String(g.name || code), have = gearByCode(code, name);
    if (have) have.code = code; else addItem({kind: 'gear', code, name, t: String(g.t || ''), qty: 1, price: 0, loc: ''});
  });
  if (news.length) S.gameDone = [...(S.gameDone || []), ...news].slice(-600);
  if (!S.inbox.length) delete S.inbox;
}
/* a ship part put into an inventory: move the one already listed, or add it. The log can't tell two of the same part apart */
function loosePart(x) {
  const mine = S.gear.filter(g => g.type === 'Ship component' && (g.code === x.code || (!g.code && samePart(g.name, x.name)))), here = mine.find(g => (g.loc || '') === x.loc);
  if (!x.loc) return;
  if (here) { here.code = x.code; here.qty = Math.max(+here.qty || 1, x.qty); return; }
  const g = mine.find(y => (+y.qty || 1) <= x.qty);
  if (g) { g.code = x.code; g.loc = x.loc; g.qty = x.qty; } else if (!mine.length) addItem(x);
}
function addItem(x) {
  const have = x.kind === 'part' ? S.gear.find(g => g.code === x.code && g.type === 'Ship component' && (g.loc || '') === (x.loc || '')) : gearByCode(x.code, x.name);
  if (have) { have.code = x.code; have.qty = (+have.qty || 1) + x.qty; }
  else S.gear.push({id: uid(), code: x.code, auto: x.t, name: x.name, type: typeOf(x), rarity: '', qty: x.qty, loc: x.loc || '', notes: [x.kind === 'part' && x.slot !== 'Other' ? x.slot : '', x.size, x.grade ? 'grade ' + x.grade : '', x.price ? 'Bought for ' + x.price.toLocaleString() + ' aUEC' + (x.shop ? ' at ' + x.shop : '') : ''].filter(Boolean).join(' · ')});
  if (x.price) S.gearNo = (S.gearNo || []).filter(c => c !== x.code);      /* bought again after being deleted */
}
function acceptInbox(x, pick) {
  const s = S.ships.find(y => y.id === pick); if (!s) return false;
  S.eids = {...(S.eids || {}), [x.eid]: s.id}; applyWaiting(s, x); return true;
}
function inboxPanel() {
  const l = (S.inbox || []).filter(x => x.kind === 'fit'); if (!l.length) return '';
  const when = x => { const t = new Date(x.t); return isNaN(t) ? '' : t.toLocaleString([], {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'}); };
  const names = a => { const m = new Map(); a.forEach(p => m.set(p.name, (m.get(p.name) || 0) + 1)); return [...m].map(([n, q]) => esc(n) + (q > 1 ? ' ×' + q : '')).join(', '); };
  const row = x => {
    const on = x.fits.flatMap(f => f.on), off = x.fits.flatMap(f => f.off), hint = [...on, ...off].filter(p => p.slot === 'Livery').map(p => norm(p.name.split(' ')[0]))[0];
    const c = x.ship ? shipCands(x.ship) : [], sorted = [...S.ships].sort((a, b) => (a.nick || a.name).localeCompare(b.nick || b.name)), first = c.length ? c : hint ? sorted.filter(s => norm(s.name).includes(hint)) : [];
    const opt = s => `<option value="${esc(s.id)}">${esc((s.nick || s.name) + (s.source ? ' · ' + s.source : '') + (s.loc ? ' · ' + s.loc : ''))}</option>`;
    return `<li style="align-items:center;flex-wrap:wrap"><span><b>${esc(x.ship || 'One of your ships')}</b> <em>loadout changed ${esc(when(x))}.${on.length ? ' On: ' + names(on) + '.' : ''}${off.length ? ' Off: ' + names(off) + '.' : ''}</em></span><span style="display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end"><select data-in-pick="${esc(x.id)}" aria-label="Which ship" style="width:auto;max-width:260px"><option value="">Choose a ship</option>${[...first, ...sorted.filter(s => !first.includes(s))].map(opt).join('')}</select><button data-in-add="${esc(x.id)}">Apply</button><button data-in-no="${esc(x.id)}">Skip</button></span></li>`;
  };
  return `<div class="syncmsg"><b>Which ship was this?</b> The game log gave only a number for these. The ledger remembers your answer.<ul class="comps" style="margin-top:8px">${l.map(row).join('')}</ul></div>`;
}
function skipInbox(x) { dropInbox(x.id); if (S.inbox && !S.inbox.length) delete S.inbox; }

let syncMsg = '';
function syncCompanion(d, quiet) {
    const before = canon([S.ships, S.gear, S.inbox, S.gearT, S.gameDone, S.pending, S.review, S.scansDone, S.scanV]);
    let upd = 0, add = 0, skip = 0;
    d.ships.forEach(c => {
      if (!c || !c.code) return;
      const model = norm(String(c.code).split('_').slice(1).join('')), full = norm(c.label || c.name);
      let s = S.ships.find(x => c.eid && x.eid === c.eid);
      if (!s) { const fits = x => { if (x.since && String(c.seen || '') < x.since) return false; const n = norm(x.name); return n === full || (model.length > 2 && n.includes(model)); }; s = S.ships.find(x => !x.eid && fits(x)) || S.ships.find(x => fits(x)); }
      if (!s) { if (!(S.ignored || []).includes(String(c.code))) { const row = {code: String(c.code), name: String(c.label || c.name), loc: c.loc && c.loc !== 'Unknown' ? String(c.loc) : '', seen: String(c.seen || ''), eid: c.eid ? String(c.eid) : ''}, at = (S.pending ||= []).findIndex(p => p.code === row.code); if (at < 0) S.pending.push(row); else if (String(row.seen) > String(S.pending[at].seen)) S.pending[at] = row; add++; } return; }
      if (c.eid && !s.eid) s.eid = String(c.eid);
      if (c.loc && c.loc !== 'Unknown' && (!s.seen || String(c.seen) >= String(s.seen))) { const nl = fixLoc(c.loc); if (c.sure === true && (LOCS.includes(nl) || / Gateway \((Stanton|Pyro|Nyx)\)$/.test(nl))) { if (s.loc !== nl) upd++; s.loc = nl; } else if (s.loc !== nl) skip++; }
      if (c.seen && (!s.seen || String(c.seen) > String(s.seen))) s.seen = String(c.seen);
    });
    fromGame(d);
    const rv = buildReview(d);
    if (quiet) { if (canon([S.ships, S.gear, S.inbox, S.gearT, S.gameDone, S.pending, S.review, S.scansDone, S.scanV]) !== before) save(); return; }
    const when = d.updated ? new Date(d.updated).toLocaleString() : 'unknown time';
    syncMsg = `Synced (${when}): ${upd} ship location${upd === 1 ? '' : 's'} updated, ${skip ? skip + ' left unchanged because the log didn\'t say clearly where the ship ended up, ' : ''}${add} unrecognised ship${add === 1 ? '' : 's'} waiting for you to confirm${d.location ? '. You were last at ' + d.location : ''}.`;
    if (rv) syncMsg += ` ${rv} screen scan result${rv === 1 ? '' : 's'} to review below.`;
    save();
}
function loadShips(d) {
  SD = {kind: d.kind, updated: String(d.updated || ''), ships: {...(SD ? SD.ships : {}), ...d.ships}};
  picUrl.forEach(u => URL.revokeObjectURL(u)); picUrl.clear();
  try { localStorage.setItem('hangarLedgerShips', JSON.stringify(SD)); } catch (e) {}
  const names = [...new Set(S.ships.map(s => s.name))], miss = names.filter(n => !sdOf(n));
  shipMsg = `RSI ship data loaded for ${names.length - miss.length} of ${names.length} ship types.${miss.length ? ' No match yet: ' + miss.join(', ') + '.' : ''}`;
  save();
}
const norm = v => String(v || '').toLowerCase().replace(/[^a-z0-9]/g, '');
function syncFile(input) {
  [...(input.files || [])].forEach(f => f.text().then(txt => {
    let d; try { d = JSON.parse(txt); } catch (e) { d = null; }
    if (okShips(d)) { loadShips(d); return; }
    if (okPledges(d)) {
      setTimeout(recheck, 50); const t = new Date(f.lastModified || Date.now()), p2 = n => String(n).padStart(2, '0'), x = applyPledges(d, `${t.getFullYear()}-${p2(t.getMonth() + 1)}-${p2(t.getDate())}`);
      shipMsg = `Pledge list loaded: ${d.length} ships.${x.added.length ? ' Added: ' + x.added.join(', ') + '.' : ' No new ships.'}${x.changed.length ? ' Moved to a different pledge: ' + x.changed.join(', ') + '.' : ''}${x.gone.length ? ' No longer in your pledges, but kept here: ' + x.gone.join(', ') + '.' : ''}`;
      save(); return;
    }
    if (!d || d.kind !== 'hangar-ledger-companion' || !Array.isArray(d.ships)) { shipMsg = d && d.kind === 'hangar-ledger-backup' ? 'That is a backup. Use Restore a backup instead.' : 'That file is not a HangarXPLOR shiplist.json.'; render(); return; }
    syncCompanion(d, false);
  }));
  input.value = '';
}

const sim = (a, b) => { const g = s => { const m = new Map(); for (let i = 0; i < s.length - 1; i++) { const k = s.slice(i, i + 2); m.set(k, (m.get(k) || 0) + 1); } return m; }; const A = g(a), B = g(b); let n = 0; A.forEach((v, k) => { n += Math.min(v, B.get(k) || 0); }); return 2 * n / Math.max(1, a.length + b.length - 2); };
const fitsShip = (model, s) => { const k = norm(model), m = norm(String(model).split(' ').slice(1).join(' ')), n = norm(s.name), nk = norm(s.nick); return !!k && (n === k || nk === k || (m.length > 2 && n.endsWith(m)) || (n.length > 10 && k.includes(n)) || (k.length > 3 && n.includes(k)) || (m.length > 4 && sim(m, norm(String(s.name).split(' ').slice(1).join(' '))) >= 0.8)); };
const shipCands = model => S.ships.filter(s => fitsShip(model, s));
/* first time a part is seen: stock if RSI lists it, otherwise not sure */
const baseStock = (s, c, useList) => { const st = sdStock(s.name).filter(x => x.slot === c.slot && !/mount|turret/i.test(x.item)); return st.some(x => samePart(x.item, c.item)) ? true : st.length && useList ? false : null; };
/* what earlier versions of the scanner left behind: rows run together, headings read as slots, mounts and lasers listed as guns */
const garbled = c => !SLOTS.includes(c.slot) && !/^[A-Z][a-z]+(-| )?[a-z]*$/.test(c.slot) || /\bL?[ -]?(Mi\S+|Weapon|Turret Weapon) Sl[oau]t\b/i.test(c.item) || /^l[ -—]?s[il1][oa]t$/i.test(c.slot)
  || (['Weapon', 'Turret weapon'].includes(c.slot) && /puck|gimbal|mining laser| turret$/i.test(c.item));
function applyComps(s, it, useList) {
  const old = (s.comps || []).filter(c => !it.again || !garbled(c)), slots = new Set(it.comps.map(c => c.slot));
  const fresh = it.comps.map(c => { const prev = old.filter(x => x.slot === c.slot), same = prev.find(x => norm(x.item) === norm(c.item)); return {slot: c.slot, item: c.item, grade: c.grade, stock: prev.length && (same || !it.again) ? (same ? same.stock : false) : baseStock(s, c, useList)}; });
  s.comps = [...old.filter(x => !slots.has(x.slot)), ...fresh];
  if (it.livery) { s.livery = liveryName(s, it.livery); if (!s.livT || it.t > s.livT) s.livT = it.t; }
}
/* neighbouring rows that are the same, shown once with a count */
const FITTED = ['Missile', 'Mining module'];
const runs = l => l.reduce((o, c) => { const p = o[o.length - 1]; if (p && ['slot', 'item', 'grade', 'stock'].every(k => p[0][k] === c[k])) p[1]++; else o.push([c, 1]); return o; }, []);
/* adds one scanned page of parts to the pages before it. Scrolled pages overlap, and a part at the top of a page has lost sight of what it's fitted to (label starts with ">") */
function joinPages(A, B) {
  const own = c => { const l = c.label.split('>').pop().trim(); return c.slot === 'Missile' ? l : l.replace(/ \d+$/, ''); }, lost = c => c.label.startsWith('>');
  const eq = (a, b) => a.slot === b.slot && norm(a.item) === norm(b.item) && (a.label === b.label || ((lost(a) || lost(b)) && own(a) === own(b)));
  let best = {k: 0};
  A.forEach((_, p) => {
    let r = 0; while (r < B.length && p + r < A.length && eq(A[p + r], B[r])) r++;
    if (r > best.k && (r === B.length || p + r === A.length || r > 1)) best = {k: r, p, down: true};
    let q = 0; while (q < B.length && p - q >= 0 && eq(A[p - q], B[B.length - 1 - q])) q++;      /* scrolled up */
    if (q > best.k && (p - q < 0 || q > 1)) best = {k: q, p: p - q + 1, down: false};
  });
  const {k, p, down} = best, rest = k ? (down ? B.slice(k) : B.slice(0, -k)) : B;
  const have = new Map(), key = c => c.slot + '|' + norm(c.item) + '|' + c.label;
  A.forEach((c, i) => { if (!k || i < p || i >= p + k) have.set(key(c), (have.get(key(c)) || 0) + 1); });
  const add = rest.filter(c => { const n = have.get(key(c)) || 0; if (n) have.set(key(c), n - 1); return !n; }), at = !k ? A.length : down ? p + k : p;
  const mid = A.slice(p || 0, (p || 0) + k).map((a, i) => { const b = down ? B[i] : B[B.length - k + i]; return lost(a) && !lost(b) ? b : a; });
  return k ? [...A.slice(0, p), ...(down ? [...mid, ...add] : [...add, ...mid]), ...A.slice(p + k)] : [...A.slice(0, at), ...add];
}
function buildReview(d) {
  const all = Array.isArray(d.scans) ? d.scans.filter(sc => sc && sc.id) : [], ver = Math.max(1, ...all.map(sc => +sc.v || 1));
  /* the scanner has improved since these were read: build the waiting list again from the saved screenshots */
  if (S.review && (S.review.v || 1) < ver && S.review.ids.every(id => all.some(sc => String(sc.id) === id))) S.review = null;
  /* scans applied before that are offered once more, so nobody has to take them again */
  const again = new Set();
  if (ver > (S.scanV || 2)) {
    all.forEach(sc => { const id = String(sc.id); if (!id.startsWith('tel-') && (S.scansDone || []).includes(id) && (S.scanV || 2) < (sc.kind === 'asop' ? 4 : 3)) again.add(id); });
    S.scansDone = (S.scansDone || []).filter(id => !again.has(id)); S.scanV = ver;
  }
  const seenIds = new Set([...(S.scansDone || []), ...((S.review && S.review.ids) || [])]);
  const scans = (Array.isArray(d.scans) ? d.scans : []).filter(sc => sc && sc.id && !seenIds.has(String(sc.id))).sort((a, b) => String(a.t).localeCompare(String(b.t)));
  if (!scans.length) return 0;
  const items = [];
  /* fleet pages taken within 15 minutes of each other are one list, even when they arrive one at a time. The game numbers
     copies of a ship ("Greycat PTV - 2"), so the same ship on two overlapping pages counts once and real duplicates all count */
  const isFleet = sc => sc.kind === 'asop' && Array.isArray(sc.result), newIds = new Set(scans.filter(isFleet).map(sc => String(sc.id))), settled = new Set(S.scansDone || []), lists = [];
  all.filter(isFleet).sort((a, b) => String(a.t).localeCompare(String(b.t))).forEach(sc => {
    const g = lists[lists.length - 1], ms = Date.parse(sc.t) || 0;
    if (g && ms - g.last < 9e5) { g.scans.push(sc); g.last = ms; } else lists.push({scans: [sc], last: ms});
  });
  lists.filter(g => g.scans.some(sc => newIds.has(String(sc.id)))).forEach(g => {
    const ids = new Set(g.scans.map(sc => String(sc.id))), gid = String(g.scans[0].id), before = ((S.review && S.review.items) || []).filter(x => ids.has(x.g));
    if (before.length) S.review.items = S.review.items.filter(x => !ids.has(x.g));
    const rows = new Map(), used = new Set();
    g.scans.forEach(sc => { const page = new Set(), live = !settled.has(String(sc.id)); sc.result.forEach(e => {
      if (!e || !e.ship) return;
      let n = +e.n || 1; while (page.has(norm(e.ship) + '|' + n)) n++;
      const key = norm(e.ship) + '|' + n, was = rows.get(key); page.add(key);
      if (!was) rows.set(key, {e, key, live, t: String(sc.t || '')});
      else { was.live = was.live || live; if (e.loc || e.status) { was.e = e; was.t = String(sc.t || ''); } }
    }); });
    /* a row half hidden at the bottom of a page is read properly on the next one */
    const all2 = [...rows.values()];
    let left = all2.filter(r => !r.e.cut || !all2.some(o => o !== r && (norm(o.e.ship) + ' ').startsWith(norm(r.e.ship) + ' ')));
    const place = e => e.status === 'Deliverable' ? '' : String(e.loc || '');
    const put = (r, s, old) => {
      used.add(s.id); if (!r.live || (s.seen && String(s.seen) > r.t)) return;      /* the ledger already knows something newer */
      const e = r.e, status = String(e.status || ''), to = place(e);
      if ((to && to !== s.loc) || (status === 'Deliverable' && s.loc) || (status && status !== (s.status || ''))) items.push({k: 'loc', id: s.id, model: String(e.ship), name: s.nick || s.name, from: s.loc || '', to: to || (status === 'Deliverable' ? '' : s.loc || ''), status, t: r.t, ok: old && old.touched ? old.ok : !!(to || status), g: gid, key: r.key, ...(old && old.touched ? {touched: true} : {}), ...(old && old.mapped ? {mapped: true} : {})});
    };
    const oldOf = r => before.find(x => x.key === r.key);
    left = left.filter(r => { const o = oldOf(r), s = o && o.mapped && S.ships.find(x => x.id === o.id); if (s) put(r, s, o); return !s; });
    const eq = (r, x) => norm(x.name) === norm(r.e.ship), at = (r, x) => (x.loc || '') === place(r.e), fits = (r, x) => fitsShip(String(r.e.ship), x);
    [(r, x) => eq(r, x) && at(r, x), eq, (r, x) => fits(r, x) && at(r, x), fits].forEach(f => {
      left = left.filter(r => { const s = S.ships.find(x => !used.has(x.id) && f(r, x)); if (s) put(r, s, oldOf(r)); return !s; });
    });
    left.filter(r => r.live).forEach(r => { const o = oldOf(r), e = r.e; items.push({k: 'new', no: +r.key.split('|')[1], model: String(e.ship), name: String(e.ship), to: place(e), status: String(e.status || ''), t: r.t, ok: !!(o && o.ok), g: gid, key: r.key, ...(o && o.touched ? {touched: true} : {})}); });
  });
  const waiting = (S.review && S.review.items) || [];
  scans.forEach(sc => {
    const used = new Set(), t = String(sc.t || '');
    const pick = model => S.ships.find(s => !used.has(s.id) && fitsShip(model, s)) || S.ships.find(s => fitsShip(model, s));
    if (sc.kind === 'asop') return;
    if (sc.kind === 'loadout' && sc.result && (sc.result.ship || (sc.result.comps || []).length || sc.result.livery)) {
      const model = String(sc.result.ship || ''), s = model ? pick(model) : null;
      const comps = (Array.isArray(sc.result.comps) ? sc.result.comps : []).map(c => ({slot: String(c.slot || ''), item: String(c.item || ''), grade: String(c.grade || ''), label: String(c.label || '')})).filter(c => c.item);
      const livery = String(sc.result.livery || '');
      if (comps.length && String(sc.id).startsWith('tel-')) {
        const exact = S.ships.filter(x => norm(x.name) === norm(model)), c = exact.length ? exact : shipCands(model);
        if (c.length === 1) { applyComps(c[0], {comps}, false); c[0].compsT = t; if (t && (!c[0].seen || t > c[0].seen)) c[0].seen = t; return; }
      }
      if (!comps.length && !livery) return;
      /* one ship takes several scans (a tab each, or scrolling): keep them together, counting overlapping rows once */
      const tel = String(sc.id).startsWith('tel-'), redo = again.has(String(sc.id)) ? {again: true} : {};
      const base = {k: 'comps', scan: !tel, id: s ? s.id : '', model, name: s ? (s.nick || s.name) : model || 'Ship name not read', t, ok: !!s, ...redo};
      /* the livery gets a line and a tick box of its own */
      if (livery) {
        const was = model && [...waiting, ...items].find(x => x.k === 'comps' && x.scan && x.livery && !x.comps.length && x.model === model);
        if (was) { was.livery = livery; if (t > was.t) was.t = t; if (!redo.again) delete was.again; } else items.push({...base, comps: [], livery});
      }
      if (!comps.length) return;
      const same = model && !tel ? [...waiting, ...items].find(x => x.k === 'comps' && x.scan && x.comps.length && x.model === model && Math.abs((Date.parse(t) || 0) - (Date.parse(x.t) || 0)) < 9e5) : null;
      if (same) {
        same.comps = joinPages(same.comps, comps);
        if (t > same.t) same.t = t;
        return;
      }
      items.push({...base, comps, livery: ''});
    }
  });
  /* scans offered again: leave out what a later scan covers or the ledger already has, and respect changes the game logged since */
  const sig = l => canon(l.map(c => c.slot + '|' + norm(c.item) + '|' + (c.grade || '')).sort());
  for (const it of items.filter(x => x.again && x.k === 'comps')) {
    const s = S.ships.find(x => x.id === it.id), fits = (Array.isArray(d.fits) ? d.fits : []).filter(f => f && f.ship && norm(f.ship) === norm(it.model) && String(f.t) > it.t);
    const list = f => k => (Array.isArray(f[k]) ? f[k] : []).filter(p => p && p.slot);
    let drop = false;
    if (it.livery) drop = !!s && (s.livery === liveryName(s, it.livery) || fits.some(f => [...list(f)('on'), ...list(f)('off')].some(p => p.slot === 'Livery')));
    else {
      fits.sort((a, b) => String(a.t).localeCompare(String(b.t))).forEach(f => {
        it.comps = swapParts(it.comps, list(f)('off').map(p => ({...p, name: String(p.name)})), list(f)('on').filter(p => SLOTS.includes(p.slot) && p.slot !== 'Other').map(p => ({slot: p.slot, item: String(p.name), grade: String(p.grade || ''), label: p.slot})));
      });
      const slots = new Set(it.comps.map(c => c.slot)), later = items.find(x => x !== it && x.model === it.model && x.t > it.t && [...slots].every(k => x.comps.some(c => c.slot === k)));
      drop = !!later || (!!s && !(s.comps || []).some(garbled) && sig(it.comps) === sig((s.comps || []).filter(c => slots.has(c.slot))));
    }
    if (drop) items.splice(items.indexOf(it), 1);
  }
  if (!items.length && !S.review) { S.scansDone = [...(S.scansDone || []), ...scans.map(sc => String(sc.id))].slice(-300); return 0; }
  S.review = {v: ver, ...(S.review && S.review.useList ? {useList: true} : {}), ids: [...((S.review && S.review.ids) || []), ...scans.map(sc => String(sc.id))], items: [...((S.review && S.review.items) || []), ...items]};
  return items.length;
}
/* true when RSI lists parts for this slot, none match the scan, and the slot was never logged before */
const offList = (s, c) => { const st = sdStock(s.name).filter(x => x.slot === c.slot && !/mount|turret/i.test(x.item));   /* RSI often lists gun mounts, not guns */
  return st.length > 0 && !(s.comps || []).some(x => x.slot === c.slot) && !st.some(x => samePart(x.item, c.item)); };
const canTick = it => it.k !== 'comps' || !!it.id;
const revCount = () => { const l = S.review ? S.review.items : []; return l.filter(it => it.ok && canTick(it)).length + ' of ' + l.length + ' ticked'; };
function reviewPanel() {
  const r = S.review; if (!r || !r.items.length) return '';
  const sel = (it, i) => { if (it.k === 'new' || (it.k === 'loc' && it.mapped)) return `<select class="revmap" data-i="${i}" style="width:auto;max-width:260px"><option value="">Add as a new ship</option>${[...S.ships].sort((a, b) => (a.nick || a.name).localeCompare(b.nick || b.name)).map(s => `<option value="${esc(s.id)}"${s.id === it.id ? ' selected' : ''}>Same as: ${esc(s.nick || s.name)}</option>`).join('')}</select>`; if (it.k === 'comps' && (!it.id || it.free)) return `<select class="revship" data-i="${i}" aria-label="Which ship" style="width:auto;max-width:260px"><option value="">Choose a ship</option>${it.model ? `<option value="+new"${it.id === '+new' ? ' selected' : ''}>Add ${esc(it.model)} as a new ship</option>` : ''}${[...S.ships].sort((a, b) => (a.nick || a.name).localeCompare(b.nick || b.name)).map(s => `<option value="${esc(s.id)}"${s.id === it.id ? ' selected' : ''}>${esc((s.nick || s.name) + (s.loc ? ' · ' + s.loc : ''))}</option>`).join('')}</select>`;
    const c = shipCands(it.model); if (c.length < 2) return ''; return `<select class="revship" data-i="${i}" style="width:auto;max-width:260px">${c.map(s => `<option value="${esc(s.id)}"${s.id === it.id ? ' selected' : ''}>${esc((s.nick || s.name) + (s.loc ? ' · ' + s.loc : ''))}</option>`).join('')}</select>`; };
  const diff = it => { const s = it.k === 'comps' && S.ships.find(x => x.id === it.id); return s ? it.comps.filter(c => offList(s, c)) : []; };
  const anyDiff = r.items.some(it => diff(it).length);
  const row = (it, i) => {
    const body = it.k === 'loc' ? `<b>${esc(it.name)}</b> <em>${esc(it.from || 'Unknown')} → ${esc(it.to || (it.status === 'Deliverable' ? 'any ASOP' : 'Unknown'))}${it.status ? ' · ' + esc(it.status) : ''}</em>`
      : it.k === 'new' ? `<b>${esc(it.name)}${it.no > 1 ? ' - ' + it.no : ''}</b> <em>not in your ledger${it.to ? ' · ' + esc(it.to) : ''}${it.status ? ' · ' + esc(it.status) : ''}. Tick to add it.</em>`
      : `<b>${esc(it.name)}</b> <em>${it.id ? '' : it.model ? 'not in your ledger yet: choose where these parts go. ' : 'choose which ship these parts belong to. '}${it.livery ? 'livery: ' + esc(it.livery) + (it.comps.length ? ' · ' : '') : ''}${it.comps.length ? 'loadout: ' : ''}${runs(it.comps.map(({slot, item, grade}) => ({slot, item, grade}))).map(([c, n]) => esc(c.slot + ': ' + (n > 1 ? n + '× ' : '') + c.item + (c.grade ? ' (' + c.grade + ')' : ''))).join(' · ')}${diff(it).length ? '<br>Not on RSI\'s stock list: ' + diff(it).map(c => esc(c.item)).join(', ') : ''}</em>`;
    return `<li style="align-items:center;gap:10px"><label style="display:flex;gap:8px;align-items:flex-start;color:var(--ink);font-size:14px"><input type="checkbox" class="revchk" data-i="${i}"${it.ok ? ' checked' : ''}${canTick(it) ? '' : ' disabled'} style="width:20px;min-height:20px;flex:none"><span>${body}</span></label>${sel(it, i)}</li>`;
  };
  return `<div class="syncmsg"><b>Screen scans to review.</b> Untick anything the scanner misread, then apply.${r.items.some(it => it.again) ? ' The scanner reads more than it used to, so your recent scans are listed again. Applying one replaces what was read before.' : ''}${r.items.some(it => it.k === 'new') ? ' Ships that aren\'t in your ledger start unticked, because the list can include loaners and rentals.' : ''}<div class="bar" style="margin:10px 0 0;align-items:center">${r.items.length > 1 ? '<button id="revAll">Select all</button><button id="revNone">Deselect all</button>' : ''}<span class="note" id="revCount" style="margin:0">${revCount()}</span>${r.items.length > 8 ? '<button class="pri" id="revApplyTop" style="margin-left:auto">Apply ticked</button>' : ''}</div><ul class="comps" style="margin-top:8px">${r.items.map(row).join('')}</ul>${anyDiff ? `<label style="display:flex;gap:8px;margin-top:10px;color:var(--ink);font-size:14px"><input type="checkbox" id="revStock"${r.useList ? ' checked' : ''} style="width:20px;min-height:20px;flex:none"><span>Mark parts that aren't on RSI's stock list as upgraded. Leave this off if RSI's list looks out of date.</span></label>` : ''}<div class="bar" style="margin:10px 0 0"><button class="pri" id="revApply">Apply ticked</button><button id="revDismiss">Dismiss all</button></div></div>`;
}
function closeReview() { if (!S.review) return; S.scansDone = [...(S.scansDone || []), ...S.review.ids].slice(-300); S.review = null; }
function applyReview() {
  const r = S.review; if (!r) return;
  r.items.forEach(it => {
    if (!it.ok) return;
    if (it.k === 'new') { S.ships.push({id: uid(), name: it.name, nick: '', source: 'aUEC', loc: it.to, status: it.status, livery: 'Stock', notes: 'Added from ASOP scan', comps: [], seen: it.t}); return; }
    if (it.k === 'comps' && it.id === '+new') { const n = {id: uid(), name: it.model, nick: '', source: 'aUEC', loc: '', livery: 'Stock', notes: 'Added from loadout scan', comps: []}; S.ships.push(n); it.id = n.id; }
    const s = S.ships.find(x => x.id === it.id); if (!s) return;
    if (it.k === 'loc') { if (it.to) s.loc = it.to; else if (it.status === 'Deliverable') s.loc = ''; s.status = it.status; if (it.t && (!s.seen || it.t > s.seen)) s.seen = it.t; }
    if (it.k === 'comps') {
      applyComps(s, it, r.useList); if (it.comps.length && (!s.compsT || it.t > s.compsT)) s.compsT = it.t;
    }
  });
  closeReview(); save();
}

function pendingPanel() {
  const p = S.pending || []; if (!p.length) return '';
  return `<div class="syncmsg"><b>Seen in game, not in your ledger.</b> These can be rentals, loaners, Arena Commander or free-fly ships. Add only the ones you own.${p.length > 1 ? ' <button data-pend-all style="min-height:32px;padding:0 10px;font-size:13px;margin-left:6px">Add all ' + p.length + '</button>' : ''}<ul class="comps" style="margin-top:8px">${p.map((x, i) => `<li style="align-items:center"><span><b>${esc(x.name)}</b> <em>${esc(x.loc)}</em></span><span style="display:flex;gap:6px"><button data-pend-add="${i}">Add</button><button data-pend-no="${i}">Not mine</button></span></li>`).join('')}</ul></div>`;
}

/* ---------- storage: one document per ship, small groups for gear and ship data, one for the rest ----------
   Every item is compared three ways (saved copy, this device, last agreed), so devices only overwrite what they changed. */
const canon = v => v === undefined ? '' : JSON.stringify(v, (k, x) => x && typeof x === 'object' && !Array.isArray(x) ? Object.fromEntries(Object.keys(x).sort().map(y => [y, x[y]])) : x);
const bucket = (k, n) => { let x = 0; for (const c of k) x = (x * 31 + c.charCodeAt(0)) >>> 0; return 'b' + x % n; };
const docOf = key => { const [t, id] = [key.slice(0, key.indexOf(':')), key.slice(key.indexOf(':') + 1)]; return t === 'ship' ? 'ships/' + id : t === 'gear' ? 'gear/' + bucket(id, 8) : t === 'sd' ? 'shipdata/' + bucket(id, 12) : 'meta/ledger'; };
const base = new Map();
function localItems() {
  const m = new Map();
  S.ships.forEach(x => m.set('ship:' + x.id, x)); S.gear.forEach(x => m.set('gear:' + x.id, x));
  if (SD) { Object.entries(SD.ships).forEach(([k, x]) => m.set('sd:' + k, x)); if (SD.updated) m.set('meta:sdUpdated', SD.updated); }
  Object.keys(S).forEach(k => { if (!['ships', 'gear', 't', 'sample'].includes(k) && S[k] !== undefined && S[k] !== null) m.set('meta:' + k, S[k]); });
  return m;
}
function setLocal(key, v) {
  const t = key.slice(0, key.indexOf(':')), id = key.slice(key.indexOf(':') + 1);
  if (t === 'ship' || t === 'gear') { const l = t === 'ship' ? S.ships : S.gear, i = l.findIndex(x => x.id === id); if (v === undefined) { if (i >= 0) l.splice(i, 1); } else if (i >= 0) l[i] = v; else l.push(v); }
  else if (t === 'sd') { SD ||= {kind: 'hangar-ledger-ships', updated: '', ships: {}}; if (v === undefined) delete SD.ships[id]; else SD.ships[id] = v; if (picUrl.has(id)) { URL.revokeObjectURL(picUrl.get(id)); picUrl.delete(id); } }
  else if (id === 'sdUpdated') { if (v) { SD ||= {kind: 'hangar-ledger-ships', updated: '', ships: {}}; SD.updated = v; } }
  else if (v === undefined) delete S[id]; else S[id] = v;
}
const itemsIn = (path, data) => { const [c, id] = path.split('/'); if (!data) return new Map(); return c === 'ships' ? new Map([['ship:' + id, data]]) : new Map(Object.entries(c === 'meta' ? data : data.items || {}).map(([k, v]) => [(c === 'gear' ? 'gear:' : c === 'shipdata' ? 'sd:' : 'meta:') + k, v])); };
function fromServer(server, owns) {      /* owns(key): does this answer cover that item? */
  const local = localItems(); let changed = false;
  new Set([...server.keys(), ...[...base.keys()].filter(owns)]).forEach(k => {
    const sv = canon(server.get(k)), lv = canon(local.get(k)), clean = lv === (base.get(k) || '');
    if (clean && lv !== sv) { setLocal(k, server.has(k) ? JSON.parse(JSON.stringify(server.get(k))) : undefined); changed = true; }
    if (sv) base.set(k, sv); else base.delete(k);
  });
  return changed;
}
let db = null, ready = false, busy = false, timer = null, wait = 0, readOnly = false;
const say = t => { $('#saveState').textContent = t; };
const cacheLocal = () => { try { localStorage.setItem('hangarLedgerCache', JSON.stringify(S)); } catch (e) {} };
function redraw() {      /* keep the search box usable when another device's change arrives */
  const el = document.activeElement, id = el && ['fq', 'gq', 'wq'].includes(el.id) ? el.id : '';
  setLists(); render(); if (id && $('#' + id)) refocus(id);
}
function save() {
  S.sample = false; cacheLocal(); render(); queue();
}
function queue(ms = 700) {
  if (readOnly) { say('View only'); return; }
  if (!ready) return;
  clearTimeout(timer); timer = setTimeout(flush, ms); say('Saving…');
}
async function flush() {
  if (busy || !db || !ready) return; busy = true;
  try {
    for (;;) {
      const local = localItems(), dirty = [...new Set([...local.keys(), ...base.keys()])].find(k => canon(local.get(k)) !== (base.get(k) || ''));
      if (!dirty) break;
      const path = docOf(dirty), mine = [...local].filter(([k]) => docOf(k) === path), id = k => k.slice(k.indexOf(':') + 1);
      const sent = new Map(mine.map(([k, v]) => [k, canon(v)])), plain = v => JSON.parse(JSON.stringify(v));
      if (path.startsWith('ships/')) { if (mine.length) await db.doc(path).set(plain(mine[0][1])); else await db.doc(path).delete(); }
      else { const o = Object.fromEntries(mine.map(([k, v]) => [id(k), plain(v)])); await db.doc(path).set(path === 'meta/ledger' ? o : {items: o}); }
      [...base.keys()].filter(k => docOf(k) === path).forEach(k => base.delete(k)); sent.forEach((v, k) => { if (v) base.set(k, v); });
      wait = 0;
    }
    say(liveText());
  } catch (e) {
    const c = e && e.code;
    if (c === 'invalid_argument') { readOnly = true; say('View only'); }
    else if (c === 'quota_exceeded') say('Storage is full: not saved');
    else if (c === 'revoked' || c === 'not_granted') say('Not saved: reopen the page');
    else { wait = Math.min(60000, (wait || 2500) * 2); say('Not saved yet, retrying'); timer = setTimeout(flush, wait); }
  }
  busy = false;
}
async function connect() {
  say('Loading…');
  db = window.hangar.db;
  const late = setTimeout(() => say('Can\'t reach your saved data yet: showing the last copy'), 10000);
  const need = new Set(['ships', 'gear', 'shipdata', 'meta']);
  const got = (c, m, server) => {
    if (m.fromCache || m.hasPendingWrites) return;
    if (ready) { if (fromServer(server, k => docOf(k).startsWith(c + '/'))) { cacheLocal(); redraw(); } return; }
    first.set(c, server); need.delete(c);
    if (need.size) return;
    clearTimeout(late);
    first.forEach((s, col) => fromServer(s, k => docOf(k).startsWith(col + '/')));
    ready = true;
    startup();
    cacheLocal(); redraw(); say('Saved'); queue(0); live();
  };
  const first = new Map(), fail = () => { clearTimeout(late); say('Lost the connection to your saved data: reopen the page'); };
  ['ships', 'gear', 'shipdata'].forEach(c => db.collection(c).onSnapshot(q => { const m = new Map(); q.docs.forEach(d => itemsIn(c + '/' + d.id, d.data()).forEach((v, k) => m.set(k, v))); got(c, q.metadata, m); }, fail));
  db.doc('meta/ledger').onSnapshot(d => got('meta', d.metadata, itemsIn('meta/ledger', d.exists ? d.data() : null)), fail);
}

/* ---------- live tracking ---------- */
let info = null, gone = false, seenGame = '', wasAboard = null, modelCount = 0;
const liveText = () => gone ? 'Not running' : info && info.tracker.log === 'watching' ? (info.online && info.location ? 'Tracking · you\'re at ' + info.location : 'Tracking') : 'Saved';
function bar(text, label, go) {
  const b = $('#deskBar'); b.hidden = !text; if (!text) return;
  b.innerHTML = `<span>${esc(text)}</span>${label ? `<button class="pri" id="deskBtn">${esc(label)}</button>` : ''}`;
  if (label) $('#deskBtn').onclick = go;
}
async function readGame() {
  const d = await hangar.api('companion').catch(() => null);
  if (d && Array.isArray(d.ships)) syncCompanion(d, true);
}
const recheck = () => { if (info && info.settings.setup) readGame(); };      /* ships were just added: match them to what the game already showed */
async function live() {
  let shown = '';
  for (;;) {
    try {
      info = await hangar.api('status'); gone = false;
      $('#ver').textContent = 'Hangar Ledger ' + info.version;
      await hangar.refresh(info.rev);
      if (!info.settings.setup) { const k = JSON.stringify([step, info.passphrase, info.settings.folder]); if (k !== shown) { shown = k; drawSetup(); } }
      else {
        if (info.companion !== '0' && info.companion !== seenGame) { seenGame = info.companion; await readGame(); }
        const t = info.tracker, toSet = () => { tab = 'settings'; render(); };
        if (t.log === 'off') bar('Choose your Star Citizen folder to start tracking.', 'Open Settings', toSet);
        else if (t.log === 'error') bar('Tracking stopped because of a problem.', 'Open Settings', toSet);
        else if (t.telemetry === 'rejected') bar('The game rejected the telemetry passphrase. It changes when you press Regenerate in game.', 'Open Settings', toSet);
        else if (info.note && F.noteSeen !== info.note) bar(info.note, 'OK', () => { setF('noteSeen', info.note); bar(''); });
        else if (!updBar()) bar('');
        if (info.models.count !== modelCount) { modelCount = info.models.count; models.clear(); }      /* more were built */
        if (info.aboard !== wasAboard) { wasAboard = info.aboard; redrawFleet(); }
        else if (tab === 'fleet') askModels();
        if (!busy) say(liveText());
        const k = JSON.stringify([t, info.lines.length, info.lines.at(-1), info.passphrase, info.startup, info.settings, info.update, info.models]);
        if (tab === 'settings' && k !== shown) { shown = k; const box = document.querySelector('.logbox'), y = window.scrollY; rSettings(); window.scrollTo(0, y); if (box) { const n = document.querySelector('.logbox'); if (n) n.scrollTop = n.scrollHeight; } }
      }
    } catch (e) { gone = true; say('Not running'); bar(info && info.update && ['downloading', 'installing'].includes(info.update.state) ? 'Installing the update. Hangar Ledger will open again by itself.' : 'Hangar Ledger isn\'t running, so changes can\'t be saved. Open it again from the Start menu.'); }
    await new Promise(done => setTimeout(done, gone ? 5000 : 3000));
  }
}

localItems().forEach((v, k) => base.set(k, canon(v)));      /* edits made before the saved data arrives still count as edits */
render(); connect();
}
