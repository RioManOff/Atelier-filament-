"use strict";
// Espace gérant : commandes, articles, codes promo, réglages. Les droits sont vérifiés par la base, pas par cette page.
const G = { d: null, edite: null, cartes: null, cotes: null };
const euroTxt = c => c == null ? "" : (c / 100).toFixed(2).replace(".", ","), cents = v => { const n = parseFloat(String(v).replace(/\s|€/g, "").replace(",", ".")); return Number.isFinite(n) ? Math.round(n * 100) : null; };
const champ = (id, nom, v = "", o = "", cl = "") => `<label class="${cl}">${nom}<input id="g-${id}" value="${esc(v)}" ${o}></label>`;
const zone = (id, nom, v = "", aide = "") => `<label class="large">${nom}<textarea id="g-${id}">${esc(v)}</textarea>${aide ? `<span class="det">${aide}</span>` : ""}</label>`;
const coche = (id, nom, v) => `<label class="case"><input type="checkbox" id="g-${id}" ${v ? "checked" : ""}><span>${nom}</span></label>`;
const val = id => $("#g-" + id).value.trim(), oui = id => $("#g-" + id).checked;

PAGES.gestion = sous => {
  if (G.refuse) return `<section class="bloc texte"><h1>Gestion</h1><p class="vide">Ce compte n'est pas celui du gérant. Tes commandes sont dans ton compte client.</p><a class="btn" href="#compte">Mon compte</a></section>`;
  if (G.retour === "nouveau") return `<section class="bloc texte"><h1>Nouveau mot de passe</h1><p style="margin-top:14px">Il remplace aussi celui de l'appli L'Appel des Cartes, car ton compte gérant est le même.</p><form class="champs" id="form-nouveau"><label class="large">Nouveau mot de passe (8 caractères minimum)<input id="g-mdp1" type="password" autocomplete="new-password" minlength="8" required></label><label class="large">Le même encore une fois<input id="g-mdp2" type="password" autocomplete="new-password" minlength="8" required></label><div class="large"><button>Enregistrer le mot de passe</button></div></form></section>`;
  if (!API.connecte()) return `<section class="bloc texte"><h1>Gestion</h1><p style="margin:14px 0 22px">Réservé au gérant. Pas de compte à créer : utilise celui de l'appli L'Appel des Cartes.</p>${G.retour === "expire" ? `<p class="erreur">Ce lien a expiré ou a déjà servi. Demande un nouveau lien.</p>` : ""}<form class="champs" id="form-connexion"><label>Adresse e-mail<input id="g-mail" type="email" autocomplete="username" required></label><label>Mot de passe<input id="g-mdp" type="password" autocomplete="current-password" required></label><div class="large achat"><button>Se connecter</button><button type="button" class="lien" data-g="oublie" style="flex:none">Mot de passe oublié</button></div></form></section>`;
  if (!G.d) { chargerGestion(); return `<section class="bloc vide">Chargement de la gestion…</section>`; }
  const o = { "": "Commandes", articles: "Articles", clients: `Clients${G.d.clients.some(c => c.oubli_le) ? " (1)".replace("1", G.d.clients.filter(c => c.oubli_le).length) : ""}`, codes: "Codes promo", reglages: "Réglages" }; if (!(sous in o)) sous = "";
  return `<section class="bloc"><div class="tete" style="margin:0"><h1>Gestion</h1>${API.demo ? `<span class="det">Essai libre : rien n'est enregistré</span>` : `<button type="button" class="lien" data-g="sortir">Se déconnecter</button>`}</div><nav class="onglets" aria-label="Gestion">${Object.entries(o).map(([k, t]) => `<a href="#gestion${k && "-" + k}" ${k === sous ? 'aria-current="page"' : ""}>${t}</a>`).join("")}</nav>${{ "": vueCommandes, articles: vueArticles, clients: vueClients, codes: vueCodes, reglages: vueReglages }[sous]()}</section>`;
};
async function chargerGestion() {
  try { if (!await API.estGerant()) { G.refuse = true; return rendre(); } await recharger(); G.d = await API.gestion(); rendre(); }
  catch (e) { dire(e.message); if (e.statut === 401) API.deconnexion(); $("#vue").innerHTML = `<section class="bloc"><h1>Gestion</h1><p class="vide">${esc(e.message)}</p><button type="button" data-g="relancer">Réessayer</button></section>`; }
}
async function maj(message) { await recharger(); G.d = await API.gestion(); G.edite = null; rendre(); dire(message); }

function vueCommandes() {
  const C = G.d.commandes, ok = C.filter(c => ["payee", "expediee", "livree"].includes(c.statut)), m = new Date().toISOString().slice(0, 7), mois = ok.filter(c => c.cree_le.startsWith(m)), bas = S.produits.filter(p => p.visible && p.stock === 0).length;
  return `<div class="chiffres"><div><b>${C.filter(c => c.statut === "payee").length}</b><span>à expédier</span></div><div><b>${euros(mois.reduce((s, c) => s + c.total, 0))}</b><span>encaissés ce mois-ci</span></div><div><b>${ok.length}</b><span>${ok.length > 1 ? "ventes" : "vente"} en tout</span></div><div><b>${bas}</b><span>${bas > 1 ? "articles épuisés" : "article épuisé"}</span></div></div>` + (C.map(c => { const k = c.client; return `<details class="cmd" data-c="${esc(c.id)}"><summary><b>${esc(c.numero)}</b><span class="puce ${c.statut}">${STATUTS[c.statut]}</span>${c.retractation_le ? `<span class="puce attente">Rétractation</span>` : ""}<span>${esc(k.nom)}</span><span class="det">${jour(c.cree_le)}</span><b>${euros(c.total)}</b></summary><div>
  ${c.lignes.map(l => `<div class="somme"><span>${l.qte} × ${esc(l.nom)} <span class="det">${esc(l.numero)}</span></span><span>${euros(l.prix * l.qte)}</span></div>`).join("")}
  <p style="margin-top:12px">${esc(k.nom)}<br>${esc(k.rue)}<br>${esc(k.cp)} ${esc(k.ville)}, ${esc(k.pays)}<br>${esc(c.email)} ${esc(k.tel)}<br>${esc(c.livraison)}, paiement ${esc((PAIEMENTS[c.paiement] || [c.paiement])[0].toLowerCase())}${c.code ? `, code ${esc(c.code)}` : ""}</p>${k.message ? `<p>Message : ${esc(k.message)}</p>` : ""}
  <div class="champs"><label>Statut<select data-k="statut" id="st-${esc(c.id)}">${Object.entries(STATUTS).map(([v, t]) => `<option value="${v}" ${v === c.statut ? "selected" : ""}>${t}</option>`).join("")}</select></label><label>Numéro de suivi<input data-k="suivi" id="su-${esc(c.id)}" value="${esc(c.suivi)}"></label><label class="large">Note pour toi<input data-k="note" id="no-${esc(c.id)}" value="${esc(c.note)}"></label></div>
  <div class="achat" style="margin-top:14px"><button type="button" data-g="statut">Enregistrer</button>${["payee", "expediee"].includes(c.statut) ? `<button type="button" class="creux" data-g="sendcloud">Envoyer à Sendcloud</button>` : ""}<a class="btn creux" href="${esc(courriel(c))}">Écrire au client</a></div></div></details>`; }).join("") || `<p class="vide">Aucune commande pour l'instant. Elles s'afficheront ici dès la première vente.</p>`);
}
function courriel(c) {
  const t = { attente: `J'ai bien reçu ta commande ${c.numero}. Elle partira dès la réception du paiement.`, payee: `Ton paiement est bien arrivé, je prépare ta commande ${c.numero}.`, expediee: `Ta commande ${c.numero} est partie.${c.suivi ? ` Numéro de suivi : ${c.suivi}` : ""}`, livree: `Ta commande ${c.numero} est arrivée. J'espère que tout te plaît !`, annulee: `Ta commande ${c.numero} est annulée.` }[c.statut];
  const corps = `Bonjour ${c.client.nom},\n\n${t}\n\n${c.lignes.map(l => `${l.qte} x ${l.nom} : ${euros(l.prix * l.qte)}`).join("\n")}\n${c.livraison} : ${euros(c.port)}\nTotal : ${euros(c.total)}\n\nConditions de vente : ${location.origin}${location.pathname}#cgv\n\n${S.reglages.nom || ""}`;
  return `mailto:${encodeURIComponent(c.email)}?subject=${encodeURIComponent("Commande " + c.numero)}&body=${encodeURIComponent(corps.replace(/\u202f|\u00a0/g, " "))}`;
}

function vueArticles() {
  if (G.edite) return formArticle(G.edite);
  return `<div class="tete"><button type="button" data-g="nouveau">Ajouter un article</button><label style="flex:0 1 320px">Chercher<input id="g-cherche" type="search"></label></div><div id="g-liste">${rangs("")}</div>`;
}
const rangs = q => S.produits.filter(p => `${p.nom} ${p.numero} ${p.extension}`.toLowerCase().includes(q.toLowerCase())).map(p => `<div class="rang">${visuel(p)}<div><p><b>${esc(p.nom)}</b></p><p class="det">${esc(p.numero || p.type)}, ${euros(p.prix)}, ${p.stock ? `stock ${p.stock}` : `<span class="reste">épuisé</span>`}${p.visible ? "" : ", masqué"}</p></div><div class="act"><button type="button" class="creux" data-g="modifier" data-id="${esc(p.id)}">Modifier</button><button type="button" class="creux" data-g="dupliquer" data-id="${esc(p.id)}">Dupliquer</button></div></div>`).join("") || `<p class="vide">Aucun article ici. Ajoute le premier avec le bouton « Ajouter un article ».</p>`;
function formArticle(p) {
  const opt = (id, nom, L, v) => `<label>${nom}<select id="g-${id}">${[...new Set([...L, v])].map(x => `<option ${x === v ? "selected" : ""}>${esc(x)}</option>`).join("")}</select></label>`;
  chargerCartes();
  return `<h2 style="margin-bottom:20px">${p.id ? "Modifier l'article" : "Nouvel article"}</h2><form class="champs" id="form-article"><div>${champ("numero", "Numéro de la carte", p.numero, 'autocomplete="off" placeholder="FB11-036"')}<ul class="sugg" id="g-sugg"></ul><span class="det" id="g-cote">Tape le numéro ou le nom : la fiche se remplit toute seule.</span></div>${champ("nom", "Nom", p.nom, "required maxlength=120")}
  ${opt("type", "Type", ["Carte", "Booster", "Display", "Lot", "Accessoire", "Autre"], p.type)}${champ("extension", "Extension", p.extension)}${champ("rarete", "Rareté", p.rarete)}${opt("etat", "État", ["", "Mint", "Near Mint", "Excellent", "Good", "Played", "Neuf, scellé"], p.etat)}${opt("langue", "Langue", ["", "Japonais", "Français", "Anglais"], p.langue)}${champ("stock", "Quantité en stock", p.stock, "type=number min=0 step=1 required")}${champ("prix", "Prix (€)", euroTxt(p.prix), 'inputmode="decimal" required')}${champ("ancien", "Prix barré (€, facultatif)", euroTxt(p.ancien_prix), 'inputmode="decimal"')}
  ${zone("description", "Description", p.description)}<div class="large"><label>Photos (4 maximum)<input type="file" id="g-photo" accept="image/*" multiple></label><div class="photos" id="g-photos" style="margin-top:12px">${vignettes(p)}</div></div>
  ${coche("visible", "Visible dans la boutique", p.visible)}${coche("vedette", "Mettre en avant sur l'accueil", p.vedette)}
  <p class="erreur large" id="g-err" role="alert" hidden></p><div class="large achat"><button>Enregistrer</button><button type="button" class="creux" data-g="fermer">Annuler</button>${p.id ? `<button type="button" class="creux" data-g="supprimer">Supprimer</button>` : ""}</div></form>`;
}
const vignettes = p => p.photos.map((u, i) => `<div><img src="${esc(urlSure(u))}" alt="Photo ${i + 1}"><button type="button" class="lien" data-g="photo-retirer" data-i="${i}">Retirer</button></div>`).join("");
function chargerCartes() {
  G.cartes ||= fetch("cartes.json").then(r => r.json()).then(o => Object.entries(o)).catch(() => { G.cartes = null; return []; });
  G.cotes ||= CONFIG.cotes ? fetch(CONFIG.cotes).then(r => r.json()).then(d => d.t).catch(() => ({})) : Promise.resolve({});
}
async function proposer(q) {
  q = q.trim().toLowerCase(); const z = $("#g-sugg"); if (q.length < 3) { z.innerHTML = ""; return; }
  const L = []; for (const [n, [nom, r]] of await G.cartes) { if (n.toLowerCase().startsWith(q) || nom.toLowerCase().includes(q)) L.push([n, nom, r]); if (L.length === 8) break; }
  if ($("#g-numero")?.value.trim().toLowerCase() === q) z.innerHTML = L.map(([n, nom, r]) => `<li><button type="button" data-g="carte" data-n="${esc(n)}" data-nom="${esc(nom)}" data-r="${esc(r)}">${esc(n.replace(/_ALT/, " alt."))} ${esc(nom)}</button></li>`).join("");
}
async function reduire(f) {
  const im = await createImageBitmap(f), k = Math.min(1, 1200 / Math.max(im.width, im.height)), c = document.createElement("canvas"); c.width = im.width * k; c.height = im.height * k;
  c.getContext("2d").drawImage(im, 0, 0, c.width, c.height);
  const en = (t, q) => new Promise(r => c.toBlob(r, t, q)), w = await en("image/webp", .84); return w?.type === "image/webp" ? w : en("image/jpeg", .86);
}

function vueClients() {
  const l = G.lien, url = l && `${location.origin}${location.pathname}#mdp-${l.jeton}`, corps = l && `Bonjour,\n\nVoici le lien pour choisir un nouveau mot de passe sur ma boutique. Il marche une seule fois, pendant 24 heures :\n\n${url}\n\nSi tu n'as rien demandé, ignore ce message.\n\n${S.reglages.nom || ""}`;
  return `${l ? `<div class="payer"><h3>Lien prêt pour ${esc(l.email)}</h3><p style="margin:8px 0 14px">Envoie-le seulement à cette adresse. Il marche une fois, pendant 24 heures.</p><div class="achat"><a class="btn" href="mailto:${encodeURIComponent(l.email)}?subject=${encodeURIComponent("Ton nouveau mot de passe")}&body=${encodeURIComponent(corps)}">Écrire au client</a><button type="button" class="creux" data-g="copier" data-id="${esc(url)}">Copier le lien</button></div></div>` : ""}${G.d.clients.map(c => `<div class="rang" style="grid-template-columns:minmax(0,1fr) auto"><div><p style="overflow-wrap:anywhere"><b>${esc(c.email)}</b></p><p class="det">Depuis le ${jour(c.cree_le)}, ${c.commandes} commande${c.commandes > 1 ? "s" : ""}</p>${c.oubli_le ? `<p class="reste">Mot de passe oublié, à lui renvoyer</p>` : ""}</div><div class="act"><button type="button" class="${c.oubli_le ? "" : "creux"}" data-g="lien" data-id="${esc(c.id)}">Nouveau mot de passe</button></div></div>`).join("") || `<p class="vide">Aucun compte client pour l'instant.</p>`}`;
}
function vueCodes() {
  return `<form class="champs" id="form-code">${champ("code", "Code", "", 'required maxlength=30 placeholder="NOEL10"')}${champ("pct", "Remise (%)", "", "type=number min=1 max=100 required")}${champ("min", "Achat minimum (€)", "", 'inputmode="decimal"')}<div class="large"><button>Créer le code</button></div></form><div style="margin-top:28px">${G.d.codes.map(c => `<div class="rang" style="grid-template-columns:1fr auto"><p><b>${esc(c.code)}</b> <span class="det">−${c.pourcent} %${c.minimum ? ` dès ${euros(c.minimum)}` : ""}${c.actif ? "" : ", désactivé"}</span></p><div class="act"><button type="button" class="creux" data-g="code-actif" data-id="${esc(c.code)}">${c.actif ? "Désactiver" : "Activer"}</button><button type="button" class="creux" data-g="code-suppr" data-id="${esc(c.code)}">Supprimer</button></div></div>`).join("") || `<p class="vide">Aucun code promo.</p>`}</div>`;
}
function vueReglages() {
  const R = S.reglages, P = G.d.prive, l = R.legal || {}, pay = R.paiements || [];
  return `<form id="form-reglages"><fieldset><legend>Boutique</legend><div class="champs">${champ("nomb", "Nom de la boutique", R.nom, "required")}${champ("email", "E-mail de contact", R.email, "type=email")}${champ("annonce", "Bandeau en haut du site (facultatif)", R.annonce, "maxlength=140", "large")}</div></fieldset>
  <fieldset><legend>Livraison</legend>${(R.livraisons || []).map((v, i) => `<div class="champs" data-liv="${i}" style="margin-bottom:22px">${champ("ln" + i, "Nom", v.nom)}${champ("ld" + i, "Précision", v.detail)}${champ("lp" + i, "Prix (€)", euroTxt(v.prix), 'inputmode="decimal"')}${champ("lo" + i, "Offerte dès (€, vide = jamais)", v.offert_des ? euroTxt(v.offert_des) : "", 'inputmode="decimal"')}<div class="large"><button type="button" class="lien" data-g="liv-suppr" data-i="${i}">Retirer ce mode</button></div></div>`).join("")}<button type="button" class="creux" data-g="liv-plus">Ajouter un mode de livraison</button></fieldset>
  <fieldset><legend>Paiement</legend>${coche("p-carte", "Carte bancaire (demande l'installation de Stripe)", pay.includes("carte"))}${coche("p-paypal", "PayPal", pay.includes("paypal"))}${coche("p-virement", "Virement", pay.includes("virement"))}<div class="champs" style="margin-top:12px">${champ("paypal", "Ton lien PayPal.me", P.paypal, 'placeholder="paypal.me/tonnom"', "large")}${zone("virement", "Coordonnées pour les virements", P.virement, "Montrées au client seulement après sa commande.")}</div></fieldset>
  <fieldset><legend>Alerte Discord</legend><div class="champs">${champ("discord", "Lien du webhook (facultatif)", P.discord, 'placeholder="https://discord.com/api/webhooks/…"', "large")}</div></fieldset>
  <fieldset><legend>Informations légales</legend><div class="champs">${[["raison", "Nom et prénom ou société"], ["statut", "Statut"], ["siret", "SIRET"], ["tel", "Téléphone"], ["delai", "Délai d'expédition"], ["mediateur", "Médiateur (nom et site)"]].map(([k, t]) => champ("l-" + k, t, l[k])).join("")}${champ("l-adresse", "Adresse", l.adresse, "", "large")}${champ("l-tva", "Mention TVA", l.tva || "TVA non applicable, article 293 B du CGI", "", "large")}</div></fieldset><button>Enregistrer les réglages</button></form>`;
}
function lireReglages() {
  const R = S.reglages;
  return { ...R, nom: val("nomb"), email: val("email"), annonce: val("annonce"), paiements: ["carte", "paypal", "virement"].filter(k => oui("p-" + k)),
    livraisons: R.livraisons.map((v, i) => ({ ...v, nom: val("ln" + i), detail: val("ld" + i), prix: cents(val("lp" + i)) ?? 0, offert_des: cents(val("lo" + i)) || 0 })),
    legal: Object.fromEntries(["raison", "statut", "siret", "tel", "delai", "mediateur", "adresse", "tva"].map(k => [k, val("l-" + k)])) };
}
const lirePrive = () => ({ ...G.d.prive, paypal: val("paypal"), virement: val("virement"), discord: val("discord") });
function lireArticle() { return { ...G.edite, numero: val("numero").toUpperCase().replace(/ ALT\.?/, "_ALT"), nom: val("nom"), type: val("type"), extension: val("extension").toUpperCase(), rarete: val("rarete"), etat: val("etat"), langue: val("langue"), stock: Math.max(0, parseInt(val("stock")) || 0), prix: cents(val("prix")), ancien_prix: cents(val("ancien")), description: val("description"), visible: oui("visible"), vedette: oui("vedette") }; }

document.addEventListener("click", async e => {
  const b = e.target.closest("[data-g]"); if (!b) return; const d = b.dataset, id = d.id;
  // Suppressions : un second appui confirme
  if (["supprimer", "code-suppr"].includes(d.g) && !d.sur) { d.sur = 1; const t = b.textContent; b.textContent = "Appuie encore pour supprimer"; setTimeout(() => { delete d.sur; b.textContent = t; }, 4000); return; }
  try {
    switch (d.g) {
      case "oublie": {
        const m = $("#g-mail"); if (!m.value.trim() || !m.checkValidity()) { dire("Écris d'abord ton adresse e-mail."); m.focus(); break; }
        b.disabled = true; await API.oublie(m.value.trim()); dire("Si ce compte existe, un e-mail vient de partir. Regarde aussi les spams."); setTimeout(() => { b.disabled = false; }, 60000); break;
      }
      case "relancer": rendre(); break;
      case "sortir": API.deconnexion(); G.d = null; G.refuse = false; rendre(); break;
      case "nouveau": G.edite = { nom: "", type: "Carte", extension: "", numero: "", rarete: "", etat: "Near Mint", langue: "Japonais", description: "", prix: null, ancien_prix: null, stock: 1, photos: [], visible: true, vedette: false }; rendre(); break;
      case "modifier": G.edite = structuredClone(article(id)); rendre(); scrollTo(0, 0); break;
      case "dupliquer": { const { id: _, cree_le, ...p } = structuredClone(article(id)); G.edite = p; rendre(); scrollTo(0, 0); break; }
      case "fermer": G.edite = null; rendre(); break;
      case "supprimer": await API.supprimerProduit(G.edite.id); await maj("Article supprimé"); break;
      case "photo-retirer": G.edite.photos.splice(+d.i, 1); $("#g-photos").innerHTML = vignettes(G.edite); break;
      case "carte": {
        $("#g-numero").value = d.n; $("#g-nom").value = d.nom; $("#g-rarete").value = d.r; $("#g-extension").value = d.n.split("-")[0]; $("#g-type").value = "Carte"; $("#g-langue").value = d.n.startsWith("FB") ? "Japonais" : "Français"; $("#g-sugg").innerHTML = ""; const de = $("#g-description"); if (!de.value.trim() || de.value === G.auto) de.value = G.auto = `${d.nom}, carte ${d.n.replace(/_.*$/, "")}${/_ALT/.test(d.n) ? " en version alternative" : ""}${d.r ? `, rareté ${d.r}` : ""}.\nExtension ${d.n.split("-")[0]}, Dragon Ball Super Card Game${d.n.startsWith("FB") ? " Fusion World" : " Masters"}.\n\nEnvoi soigné : carte sous sleeve, dans une enveloppe protégée.`;
        const c = (await G.cotes)[d.n]; $("#g-cote").textContent = c ? `Tendance Cardmarket : ${euros(Math.round(c * 100))}` : "Fiche remplie. Ajoute le prix et tes photos."; break;
      }
      case "statut": { const z = b.closest("[data-c]"), v = k => $(`[data-k=${k}]`, z).value; b.disabled = true; await API.statut(z.dataset.c, v("statut"), v("suivi"), v("note")); await maj("Commande enregistrée"); break; }
      case "sendcloud": {
        const code = prompt("Code exact de l’option Sendcloud (shipping_option_code). Il doit correspondre au transporteur choisi.");
        if (!code || !code.trim()) break;
        if (!confirm("Créer et annoncer le colis dans Sendcloud ? Cette action peut facturer une étiquette.")) break;
        b.disabled = true;
        const r = await API.sendcloud(b.closest("[data-c]").dataset.c, code.trim());
        if (r.label_base64) {
          const raw = atob(r.label_base64), bytes = new Uint8Array(raw.length);
          for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
          const url = URL.createObjectURL(new Blob([bytes], { type: r.mime_type || "application/pdf" }));
          const a = document.createElement("a"); a.href = url; a.download = `Etiquette-${r.numero || "commande"}.pdf`; a.click();
          setTimeout(() => URL.revokeObjectURL(url), 30000);
        }
        b.disabled = false; await maj(r.suivi ? `Étiquette créée. Suivi : ${r.suivi}` : "Étiquette créée dans Sendcloud"); break;
      }
      case "lien": { b.disabled = true; const c = G.d.clients.find(x => x.id === id); G.lien = { email: c.email, jeton: await API.lienClient(id) }; c.oubli_le = null; rendre(); scrollTo(0, 0); break; }
      case "copier": await navigator.clipboard.writeText(id); dire("Lien copié"); break;
      case "code-actif": { const c = G.d.codes.find(x => x.code === id); await API.enregistrerCode({ ...c, actif: !c.actif }); await maj(c.actif ? "Code désactivé" : "Code activé"); break; }
      case "code-suppr": await API.supprimerCode(id); await maj("Code supprimé"); break;
      case "liv-plus": case "liv-suppr": S.reglages = lireReglages(); G.d.prive = lirePrive(); if (d.g === "liv-plus") S.reglages.livraisons.push({ id: "l" + Date.now(), nom: "", detail: "", prix: 0, offert_des: 0, adresse: true }); else S.reglages.livraisons.splice(+d.i, 1); rendre(); dire("Pense à enregistrer les réglages"); break;
    }
  } catch (x) { dire(x.message); b.disabled = false; }
});
document.addEventListener("input", e => { if (e.target.id === "g-numero") proposer(e.target.value); if (e.target.id === "g-cherche") $("#g-liste").innerHTML = rangs(e.target.value); });
document.addEventListener("change", async e => {
  if (e.target.id !== "g-photo") return;
  const p = G.edite, L = [...e.target.files].slice(0, 4 - p.photos.length); if (!L.length) return dire("4 photos maximum");
  G.envoi = (async () => { for (const f of L) { dire("Envoi de la photo…"); p.photos.push(await API.envoyerPhoto(await reduire(f))); if ($("#g-photos")) $("#g-photos").innerHTML = vignettes(p); } dire("Photos ajoutées"); })().catch(x => dire("Photo refusée : " + x.message)); e.target.value = "";
});
document.addEventListener("submit", async e => {
  const f = e.target.id; if (!["form-connexion", "form-nouveau", "form-article", "form-code", "form-reglages"].includes(f)) return;
  e.preventDefault(); const b = $("button:not([type])", e.target); b.disabled = true;
  try {
    if (f === "form-nouveau") { const a = $("#g-mdp1").value; if (a !== $("#g-mdp2").value) throw new Error("Les deux mots de passe sont différents."); await API.changerMdp(a); G.retour = null; rendre(); dire("Mot de passe enregistré"); }
    if (f === "form-connexion") { await API.connexion(val("mail"), $("#g-mdp").value); G.refuse = false; rendre(); }
    if (f === "form-article") { await G.envoi; const p = lireArticle(); if (p.prix == null || p.prix < 0) throw new Error("Indique un prix, par exemple 4,50."); await API.enregistrerProduit(p); await maj("Article enregistré"); }
    if (f === "form-code") { await API.enregistrerCode({ code: val("code").toUpperCase(), pourcent: +val("pct"), minimum: cents(val("min")) || 0, actif: true }); await maj("Code créé"); }
    if (f === "form-reglages") { const r = lireReglages(), p = lirePrive(); if (r.paiements.includes("paypal") && !p.paypal) throw new Error("Ajoute ton lien PayPal.me, ou décoche PayPal."); if (r.paiements.includes("virement") && !p.virement) throw new Error("Ajoute tes coordonnées bancaires, ou décoche Virement."); await API.enregistrerReglages(r, p); await maj("Réglages enregistrés"); }
  } catch (x) { b.disabled = false; const z = $("#g-err"); if (z) { z.textContent = x.message; z.hidden = false; } else dire(/invalid login/i.test(x.message) ? "E-mail ou mot de passe incorrect." : x.message); }
});
