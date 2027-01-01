"use strict";
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const euros = c => (c / 100).toLocaleString("fr-FR", { style: "currency", currency: "EUR" });
const jour = d => new Date(d).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
const urlSure = u => /^(https:\/\/|data:image\/|images\/)/.test(u) ? u : "";
const S = { produits: [], reglages: {}, panier: API.garde.lire("cr-panier", []), code: null, filtres: { q: "", type: "", ext: "", rar: "", tri: "recent" }, derniere: null };
const STATUTS = { attente: "En attente de paiement", payee: "Payée", expediee: "Expédiée", livree: "Livrée", annulee: "Annulée" };
const PAIEMENTS = { carte: ["Carte bancaire", "Paiement sécurisé par Stripe"], paypal: ["PayPal", "Lien de paiement après la commande"], virement: ["Virement", "Coordonnées bancaires après la commande"] };
const PAGES = {};
let minuterie;
function dire(t) { ($("dialog[open]") || document.body).append($("#toast")); $("#toast").textContent = t; clearTimeout(minuterie); minuterie = setTimeout(() => { $("#toast").textContent = ""; }, 4000); }
const article = id => S.produits.find(p => p.id === id);
const court = p => p.numero.replace(/_ALT\d*$/, " alt.");

function visuel(p, i = 0) {
  const ph = urlSure(p.photos?.[i] || "");
  if (ph) return `<span class="visu"><img src="${esc(ph)}" alt="${esc(p.nom)}" loading="lazy"></span>`;
  return `<span class="visu dessin">${VISUELS(p)}</span>`;
}
const prix = p => `<p class="prix">${euros(p.prix)}${p.ancien_prix > p.prix ? `<s>${euros(p.ancien_prix)}</s>` : ""}</p>`;
const tuile = p => { const pct = p.ancien_prix > p.prix ? Math.round(100 - p.prix * 100 / p.ancien_prix) : 0, b = !p.stock ? "Épuisé" : pct ? `−${pct} %` : p.stock === 1 ? "Dernier" : ""; return `<li class="${p.stock ? "" : "epuise"}"><a href="#p-${esc(p.id)}"><span class="cadre">${b ? `<span class="badge">${b}</span>` : ""}${visuel(p)}</span><h3>${esc(p.nom)}</h3></a><p class="det">${esc([court(p) || p.type, p.rarete, p.langue].filter(Boolean).join(", "))}</p><div class="pied">${prix(p)}${p.stock ? `<button type="button" class="plus" data-ajout="${esc(p.id)}" aria-label="Ajouter ${esc(p.nom)} au panier">+</button>` : ""}</div></li>`; };

/* ---------- Panier ---------- */
const lignes = () => S.panier.map(l => ({ ...l, p: article(l.id) })).filter(l => l.p);
const sousTotal = () => lignes().reduce((s, l) => s + l.p.prix * l.qte, 0);
function changer(id, delta) {
  const p = article(id), l = S.panier.find(x => x.id === id), q = (l?.qte || 0) + delta;
  if (delta > 0 && q > p.stock) { dire(`Il en reste ${p.stock}, tu as tout pris.`); return false; }
  if (l) l.qte = q; else S.panier.push({ id, qte: q });
  S.panier = S.panier.filter(x => x.qte > 0); API.garde.ecrire("cr-panier", S.panier); dessinerPanier(); return true;
}
function dessinerPanier() {
  document.body.append($("#toast"));
  const L = lignes(); $("#nb").textContent = L.reduce((s, l) => s + l.qte, 0);
  $("#panier").innerHTML = `<div class="somme"><h2>Panier</h2><button type="button" class="creux" data-fermer>Fermer</button></div>` + (L.length ? `<ul class="lignes">${L.map(({ p, qte }) => `<li class="ligne">${visuel(p)}<p>${esc(p.nom)}</p><b>${euros(p.prix * qte)}</b><div class="bas"><span class="qte"><button type="button" data-moins="${esc(p.id)}" aria-label="Retirer un exemplaire de ${esc(p.nom)}">−</button><b>${qte}</b><button type="button" data-plus="${esc(p.id)}" aria-label="Ajouter un exemplaire de ${esc(p.nom)}">+</button></span><button type="button" class="lien" data-retirer="${esc(p.id)}">Retirer</button></div></li>`).join("")}</ul><div><div class="somme tot"><span>Sous-total</span><span>${euros(sousTotal())}</span></div><p class="det">Livraison calculée à l'étape suivante.</p><a class="btn" style="width:100%;margin-top:12px" href="#commande">Passer la commande</a></div>` : `<p class="vide">Ton panier est vide. Ajoute une carte pour commencer.</p><a class="btn" href="#catalogue">Voir les articles</a>`);
}

/* ---------- Pages ---------- */
PAGES.accueil = () => {
  const dispo = S.produits.filter(p => p.visible && p.stock > 0), v = [...dispo.filter(p => p.vedette), ...dispo.filter(p => !p.vedette)], m = v.slice(0, 5), lib = S.reglages.livraisons?.find(l => l.offert_des);
  const types = [...new Set(dispo.map(p => p.type))], noms = { Carte: "Cartes à l'unité", Booster: "Boosters", Display: "Displays", Lot: "Lots", Accessoire: "Accessoires" };
  return `<section class="hero"><img class="logo" src="logo.webp" alt="" width="512" height="512"><div class="txt"><h1>Trouve la carte qui manque à ta collection</h1><p>Dragon Ball Fusion World et Masters, à l'unité ou scellé. En stock et expédié de France.</p><form id="chercher"><input id="h-q" type="search" placeholder="Son Goku, FB11-036…" aria-label="Chercher une carte"><button>Chercher</button></form></div><div class="main">${m.map((p, i) => `<a href="#p-${esc(p.id)}" aria-label="${esc(p.nom)}, ${euros(p.prix)}" style="--k:${i - (m.length - 1) / 2}">${visuel(p)}</a>`).join("")}</div></section>
  <ul class="atouts"><li><svg viewBox="0 0 24 24"><path d="M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6z"/><path d="M8.500 12l2.500 2.500 4.500-5"/></svg><span><b>Bien protégé</b>Sleeve et enveloppe renforcée</span></li><li><svg viewBox="0 0 24 24"><path d="M2 6h12v11H2zM14 10h4l4 4v3h-8z"/><circle cx="7" cy="18" r="2"/><circle cx="18" cy="18" r="2"/></svg><span><b>Envoi suivi</b>${lib ? `Offert dès ${euros(lib.offert_des).replace(",00", "")}` : "Numéro de suivi fourni"}</span></li><li><svg viewBox="0 0 24 24"><path d="M4 12a8 8 0 108-8H6M9 1L6 4l3 3"/></svg><span><b>14 jours</b>pour changer d'avis</span></li></ul>
  ${types.length > 1 ? `<section class="bloc"><h2>Acheter par type</h2><div class="rayons">${types.map(t => `<button type="button" data-rayon="${esc(t)}">${`<span class="visu dessin">${VISUELS(dispo.find(p => p.type === t))}</span>`}<b>${esc(noms[t] || t)}</b></button>`).join("")}</div></section>` : ""}
  <section class="bloc"><div class="tete"><h2>Derniers arrivages</h2><a href="#catalogue">Tout voir</a></div><ul class="grille">${dispo.slice(0, 8).map(tuile).join("") || `<li class="vide">Les premiers articles arrivent bientôt.</li>`}</ul></section>`;
};
function resultats() {
  const f = S.filtres, q = f.q.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").split(/\s+/).filter(Boolean);
  const L = S.produits.filter(p => { const t = [p.nom, p.numero, p.extension, p.type, p.rarete].join(" ").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); return p.visible && q.every(m => t.includes(m)) && (!f.type || p.type === f.type) && (!f.ext || p.extension === f.ext) && (!f.rar || p.rarete === f.rar); });
  const tri = { bas: (a, b) => a.prix - b.prix, haut: (a, b) => b.prix - a.prix, nom: (a, b) => a.nom.localeCompare(b.nom, "fr") }[f.tri]; if (tri) L.sort(tri);
  L.sort((a, b) => !a.stock - !b.stock);
  $("#compte").textContent = L.length + (L.length > 1 ? " articles" : " article");
  $("#liste").innerHTML = L.slice(0, S.combien).map(tuile).join("") || `<li class="vide">Rien ne correspond. Essaie un numéro comme FB11-036, ou retire un filtre.</li>`;
  $("#plus").hidden = L.length <= S.combien;
}
PAGES.catalogue = () => {
  const val = k => [...new Set(S.produits.filter(p => p.visible).map(p => p[k]).filter(Boolean))].sort((a, b) => a.localeCompare(b, "fr", { numeric: true })), f = S.filtres; S.combien = 48;
  const sel = (id, nom, L, tout) => `<label>${nom}<select id="f-${id}" data-filtre="${id}">${tout ? `<option value="">${tout}</option>` : ""}${L.map(x => { const [v, t] = Array.isArray(x) ? x : [x, x]; return `<option value="${esc(v)}" ${f[id] === v ? "selected" : ""}>${esc(t)}</option>`; }).join("")}</select></label>`;
  setTimeout(resultats);
  return `<section class="bloc"><div class="tete"><h1>Articles</h1><span id="compte"></span></div><div class="filtres"><label>Recherche<input id="f-q" data-filtre="q" type="search" placeholder="Nom ou numéro" value="${esc(f.q)}"></label>${sel("type", "Type", val("type"), "Tous")}${sel("ext", "Extension", val("extension"), "Toutes")}${sel("rar", "Rareté", val("rarete"), "Toutes")}${sel("tri", "Trier par", [["recent", "Plus récents"], ["bas", "Prix croissant"], ["haut", "Prix décroissant"], ["nom", "Nom"]])}</div><ul class="grille" id="liste"></ul><p style="margin-top:28px"><button type="button" class="creux" id="plus" hidden>Voir plus d'articles</button></p></section>`;
};
PAGES.p = id => {
  const p = article(id); if (!p) return `<section class="bloc"><h1>Cet article n'est plus en vente</h1><p class="vide">Il a peut-être été vendu.</p><a class="btn" href="#catalogue">Voir les articles</a></section>`;
  const dl = [["Type", p.type], ["Numéro", court(p)], ["Extension", p.extension], ["Rareté", p.rarete], ["Langue", p.langue], ["État", p.etat]].filter(x => x[1]), s = S.produits.filter(x => x.id !== p.id && x.visible && x.stock && x.extension === p.extension).slice(0, 4);
  return `<section class="bloc"><div class="fiche"><div><div id="grande">${visuel(p)}</div>${p.photos?.length > 1 ? `<div class="minis">${p.photos.map((u, i) => `<button type="button" data-photo="${i}" data-de="${esc(p.id)}" aria-label="Photo ${i + 1}"><img src="${esc(urlSure(u))}" alt=""></button>`).join("")}</div>` : ""}</div><div><h1>${esc(p.nom)}</h1>${prix(p)}<div class="achat"><button type="button" data-ajout="${esc(p.id)}" ${p.stock ? "" : "disabled"}>${p.stock ? "Ajouter au panier" : "Épuisé"}</button>${p.stock && p.stock < 4 ? `<span class="reste">Plus que ${p.stock} en stock</span>` : ""}</div><dl>${dl.map(([a, b]) => `<div><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join("")}</dl><p class="desc">${esc(p.description)}</p><p class="det">Livraison : ${(S.reglages.livraisons || []).map(l => `${esc(l.nom)} ${euros(l.prix)}`).join(", ")}.</p></div></div></section>${s.length ? `<section class="bloc"><div class="tete"><h2>Aussi en ${esc(p.extension)}</h2></div><ul class="grille">${s.map(tuile).join("")}</ul></section>` : ""}`;
};

const brouillon = { lire() { try { return JSON.parse(sessionStorage.getItem("cr-client")) || {}; } catch { return {}; } }, ecrire(v) { try { sessionStorage.setItem("cr-client", JSON.stringify(v)); } catch {} } };
PAGES.commande = () => {
  if (!lignes().length) return `<section class="bloc"><h1>Ton panier est vide</h1><p class="vide">Ajoute un article avant de commander.</p><a class="btn" href="#catalogue">Voir les articles</a></section>`;
  const ici = API.client(); if (ici != null && !S.mes) API.mesCommandes().then(r => { S.mes = r; if (r.client && location.hash === "#commande" && !brouillon.lire().nom) rendre(); }).catch(() => {});
  const b = { ...(ici != null && { ...S.mes?.client, message: "", livraison: "", paiement: "", email: S.mes?.client?.email || ici }), ...Object.fromEntries(Object.entries(brouillon.lire()).filter(([, v]) => v)) }, R = S.reglages, liv = R.livraisons || [], pay = (R.paiements || []).filter(k => PAIEMENTS[k]);
  const c = (id, nom, auto, o = "") => `<label class="${o.includes("large") ? "large" : ""}">${nom}<input id="c-${id}" name="${id}" autocomplete="${auto}" value="${esc(b[id])}" ${o.replace("large", "")}></label>`;
  setTimeout(recap);
  return `<section class="bloc"><h1 style="margin-bottom:28px">Commande</h1><form class="commande" id="form-commande"><div>
  <fieldset><legend>Tes coordonnées</legend>${ici == null ? `<p class="det" style="margin-bottom:14px">Déjà un compte ? <a href="#compte" data-retour="1">Connecte-toi</a> pour remplir plus vite. Tu peux aussi commander sans compte.</p>` : ""}<div class="champs">${c("nom", "Prénom et nom", "name", "required maxlength=100")}${c("email", "Adresse e-mail", "email", "required type=email maxlength=150")}${c("tel", "Téléphone (pour le transporteur)", "tel", "type=tel maxlength=30")}${c("rue", "Adresse", "street-address", "required large maxlength=200")}${c("cp", "Code postal", "postal-code", "required maxlength=12")}${c("ville", "Ville", "address-level2", "required maxlength=100")}<label>Pays<select id="c-pays" name="pays">${["France", "Belgique", "Luxembourg", "Suisse"].map(x => `<option ${b.pays === x ? "selected" : ""}>${x}</option>`).join("")}</select></label><label class="large">Message (facultatif)<textarea id="c-message" name="message" maxlength="500">${esc(b.message)}</textarea></label></div></fieldset>
  <fieldset><legend>Livraison</legend>${liv.map((l, i) => `<label class="choix"><input type="radio" name="livraison" value="${esc(l.id)}" ${b.livraison === l.id || (!b.livraison && !i) ? "checked" : ""} required><span>${esc(l.nom)}<small>${esc(l.detail)}${l.offert_des ? `, offert dès ${euros(l.offert_des)}` : ""}</small></span><b>${euros(l.prix)}</b></label>`).join("")}</fieldset>
  <fieldset><legend>Paiement</legend>${pay.map((k, i) => `<label class="choix"><input type="radio" name="paiement" value="${k}" ${b.paiement === k || (!pay.includes(b.paiement) && !i) ? "checked" : ""} required><span>${PAIEMENTS[k][0]}<small>${PAIEMENTS[k][1]}</small></span></label>`).join("") || `<p class="erreur">Les commandes ouvrent bientôt : aucun moyen de paiement n'est encore actif.</p>`}</fieldset></div>
  <aside class="recap"><h2>Récapitulatif</h2><div id="recap"></div><div class="code"><label>Code promo<input id="c-code" autocomplete="off" value="${esc(S.code?.code)}"></label><button type="button" class="creux" id="appliquer">Appliquer</button></div><label class="case"><input type="checkbox" id="c-cgv" required><span>J'accepte les <a href="#cgv">conditions de vente</a></span></label><p class="erreur" id="err" role="alert" hidden></p><button style="width:100%;margin-top:12px" ${pay.length ? "" : "disabled"}>Commander et payer</button></aside></form></section>`;
};
function recap() {
  const f = $("#form-commande"); if (!f) return;
  const st = sousTotal(); if (S.code && st < S.code.minimum) S.code = null;
  const l = S.reglages.livraisons?.find(x => x.id === f.livraison?.value), rem = S.code ? Math.round(st * S.code.pourcent / 100) : 0, port = !l ? 0 : l.offert_des && st - rem >= l.offert_des ? 0 : l.prix;
  $("#recap").innerHTML = lignes().map(x => `<div class="somme"><span>${x.qte} × ${esc(x.p.nom)}</span><span>${euros(x.p.prix * x.qte)}</span></div>`).join("") + (rem ? `<div class="somme"><span>Code ${esc(S.code.code)}</span><span>−${euros(rem)}</span></div>` : "") + `<div class="somme"><span>Livraison</span><span>${port ? euros(port) : "Offerte"}</span></div><div class="somme tot"><span>Total</span><span>${euros(st - rem + port)}</span></div>`;
}
function detail(c) {
  const rang = ["attente", "payee", "expediee", "livree"].indexOf(c.statut), pp = (c.payer?.paypal || "").replace(/^https?:\/\/(www\.)?/, "").replace(/^paypal\.(me|com\/paypalme)\//, "").replace(/[^\w.-]/g, "");
  return `${rang < 0 ? `<p class="erreur">Cette commande est annulée.</p>` : `<ol class="etapes">${["Commandée", "Payée", "Expédiée", "Livrée"].map((t, i) => `<li class="${i <= rang ? "fait" : ""}">${t}</li>`).join("")}</ol>`}
  ${c.statut === "attente" ? `<div class="payer"><h3 style="margin-bottom:10px">Reste à payer : ${euros(c.total)}</h3>${c.paiement === "carte" ? (c.jeton ? `<button type="button" class="payer-carte" data-n="${esc(c.numero)}" data-j="${esc(c.jeton)}">Payer par carte</button>` : `<p>Le paiement est en cours de vérification.</p>`) : pp ? `<p>Indique ${esc(c.numero)} dans le message PayPal.</p><a class="btn" target="_blank" rel="noopener" href="https://www.paypal.com/paypalme/${esc(pp)}/${(c.total / 100).toFixed(2)}EUR">Payer avec PayPal</a>` : c.payer?.virement ? `<pre>${esc(c.payer.virement)}</pre><p style="margin:0">Libellé du virement : <b>${esc(c.numero)}</b></p>` : `<p>Je te contacte par e-mail pour le paiement.</p>`}</div>` : ""}
  ${c.suivi ? `<p>Numéro de suivi : <b>${esc(c.suivi)}</b></p>` : ""}
  ${c.lignes.map(l => `<div class="somme"><span>${l.qte} × ${esc(l.nom)}</span><span>${euros(l.prix * l.qte)}</span></div>`).join("")}${c.remise ? `<div class="somme"><span>Remise</span><span>−${euros(c.remise)}</span></div>` : ""}<div class="somme"><span>${esc(c.livraison)}</span><span>${c.port ? euros(c.port) : "Offerte"}</span></div><div class="somme tot"><span>Total</span><span>${euros(c.total)}</span></div>`;
}
PAGES.merci = () => {
  const c = S.derniere || API.garde.lire("cr-derniere", null);
  if (!c) return PAGES.suivi();
  if (!S.derniere) API.suivi(c.numero, c.email).then(n => { if (n) { S.derniere = { ...c, ...n }; if (location.hash === "#merci") rendre(); } }).catch(() => {});
  return `<section class="bloc texte"><h1>Merci, commande <span class="un">${esc(c.numero)}</span> enregistrée</h1><p style="margin-top:16px">Note bien ce numéro : avec ton adresse e-mail, il te permet de suivre la commande à tout moment.</p>${detail(c)}${API.client() == null ? `<div class="payer"><h3>Crée ton compte pour la retrouver</h3><p style="margin-top:8px">Choisis un mot de passe : cette commande et les suivantes seront dans « Compte ».</p><form class="champs" id="form-inscription" data-n="${esc(c.numero)}" data-e="${esc(c.email)}">${champsCompte("i", c.email, true)}</form></div>` : ""}<p style="margin-top:24px"><a class="btn creux" href="${API.client() == null ? "#suivi" : "#compte"}">Suivre ma commande</a></p></section>`;
};
/* ---------- Compte client ---------- */
const champsCompte = (id, mail, neuf) => `<label class="large">Adresse e-mail<input id="k-mail${id}" name="mail" type="email" autocomplete="username" required value="${esc(mail)}"></label><label class="large">Mot de passe${neuf ? " (8 caractères minimum)" : ""}<input id="k-mdp${id}" name="mdp" type="password" autocomplete="${neuf ? "new" : "current"}-password" ${neuf ? 'minlength="8"' : ""} required></label><div class="large"><button>${neuf ? "Créer mon compte" : "Se connecter"}</button></div>`;
const deuxMdp = () => `<label class="large">Nouveau mot de passe (8 caractères minimum)<input id="m-1" name="m1" type="password" autocomplete="new-password" minlength="8" maxlength="72" required></label><label class="large">Le même encore une fois<input id="m-2" name="m2" type="password" autocomplete="new-password" minlength="8" maxlength="72" required></label>`;
PAGES.compte = () => {
  if (S.jetonMdp) return `<section class="bloc texte"><h1 style="margin-bottom:20px">Nouveau mot de passe</h1><form class="champs" id="form-mdp-lien">${deuxMdp()}<div class="large"><button>Enregistrer le mot de passe</button></div></form></section>`;
  if (API.client() == null) { const neuf = S.compteNeuf; return `<section class="bloc texte"><h1>${neuf ? "Créer mon compte" : "Mon compte"}</h1><p style="margin:14px 0 20px">${neuf ? "Pour suivre toutes tes commandes au même endroit. Ce compte est propre à la boutique, il est différent de celui de l'appli." : "Retrouve tes commandes, leur suivi et tes paiements."}</p><div class="onglets" role="group" aria-label="Compte"><button type="button" data-compte="0" aria-pressed="${!neuf}">J'ai un compte</button><button type="button" data-compte="1" aria-pressed="${!!neuf}">Nouveau client</button></div><form class="champs" id="form-${neuf ? "inscription" : "client"}">${champsCompte("", "", neuf)}</form>${neuf ? `<p class="det" style="margin-top:14px">Tes données servent seulement à tes commandes. <a href="#confidentialite">En savoir plus</a></p>` : `<p style="margin-top:10px"><button type="button" class="lien" id="oubli-client">Mot de passe oublié</button></p>`}<p style="margin-top:18px">Commande passée sans compte ? <a href="#suivi">La suivre avec son numéro</a></p></section>`; }
  API.mesCommandes().then(r => { S.mes = r; montrerCompte(); }).catch(x => { const z = $("#mes"); if (API.client() == null) return rendre(); if (z) z.innerHTML = `<p class="erreur">${esc(x.message)}</p>`; });
  return `<section class="bloc texte"><div class="tete"><div><h1>Mon compte</h1><p class="det" style="margin-top:8px">${esc(API.client())}</p></div><button type="button" class="creux" id="sortir-client">Se déconnecter</button></div><h2 style="margin-top:0">Mes commandes</h2><div id="mes"><p class="vide">Chargement de tes commandes…</p></div><details style="margin-top:28px"><summary class="lien">Ajouter une commande passée sans compte</summary><form class="champs" id="form-rattacher" style="margin-top:14px"><label>Numéro de commande<input id="r-num" required placeholder="C-1001"></label><label>Adresse e-mail utilisée<input id="r-mail" type="email" required></label><div class="large"><button>Ajouter à mon compte</button></div></form></details>
  <details><summary class="lien">Changer mon mot de passe</summary><form class="champs" id="form-mdp" style="margin-top:14px"><label class="large">Mot de passe actuel<input id="m-0" name="m0" type="password" autocomplete="current-password" required></label>${deuxMdp()}<div class="large"><button>Changer le mot de passe</button></div></form></details>
  <details><summary class="lien">Supprimer mon compte</summary><p style="margin-top:12px">Ton compte est effacé tout de suite. Tes commandes en cours sont quand même livrées, et le vendeur les garde pour sa comptabilité.</p><form class="champs" id="form-supprimer"><label class="large">Mot de passe<input id="m-s" name="m0" type="password" autocomplete="current-password" required></label><div class="large"><button class="creux">Supprimer définitivement</button></div></form></details></section>`;
};
function montrerCompte() {
  const z = $("#mes"); if (!z || !S.mes) return;
  z.innerHTML = S.mes.commandes.map((c, i) => `<details class="cmd" ${i ? "" : "open"}><summary><b>${esc(c.numero)}</b><span class="puce ${esc(c.statut)}">${STATUTS[c.statut] || ""}</span><span class="det">${jour(c.cree_le)}</span><b>${euros(c.total)}</b></summary><div>${detail(c)}${retractation(c, c.email)}</div></details>`).join("") || `<p class="vide">Aucune commande pour l'instant. Elles s'afficheront ici dès ton premier achat.</p><a class="btn" href="#catalogue">Voir les articles</a>`;
}
PAGES.suivi = () => { const d = S.derniere || API.garde.lire("cr-derniere", {}) || {}; return `<section class="bloc texte"><h1 style="margin-bottom:24px">Ma commande</h1><form class="champs" id="form-suivi"><label>Numéro de commande<input id="s-num" required placeholder="C-1001" value="${esc(d.numero)}"></label><label>Adresse e-mail<input id="s-mail" type="email" required value="${esc(d.email)}"></label><div class="large"><button>Voir la commande</button></div></form>${API.client() == null ? `<p class="det" style="margin-top:14px">Avec un <a href="#compte">compte</a>, tes commandes sont toutes au même endroit.</p>` : ""}<div id="res-suivi" style="margin-top:28px"></div></section>`; };
const retractation = (c, email) => `<div style="margin-top:22px">${c.retractation_le ? `<p><b>Rétractation demandée le ${jour(c.retractation_le)}.</b> Je te contacte par e-mail pour le retour et le remboursement.</p>` : c.statut !== "annulee" ? `<details><summary class="lien">Renoncer au contrat ici</summary><p style="margin-top:12px">Tu as 14 jours après la réception pour changer d'avis, sans donner de raison. Le retour se fait dans les 14 jours suivants.</p><button type="button" class="clair retracter" data-n="${esc(c.numero)}" data-e="${esc(email)}">Confirmer la rétractation</button></details>` : ""}</div>`;
function montrerSuivi(c, email) {
  $("#res-suivi").innerHTML = `<h2>Commande ${esc(c.numero)}</h2><p class="det">Passée le ${jour(c.cree_le)}</p>${detail(c)}${retractation(c, email)}`;
}
const L = () => S.reglages.legal || {}, trou = (v, t) => v ? esc(v) : `<b>[${t} à compléter]</b>`;
PAGES.contact = () => { const m = S.reglages.email; return `<section class="bloc texte"><h1>Contact</h1><p style="margin-top:18px">Une question sur une carte, son état, un lot ? Écris-moi et je te réponds avec des photos si besoin.</p>${m ? `<a class="btn" href="mailto:${esc(m)}">${esc(m)}</a>` : trou("", "adresse e-mail")}</section>`; };
PAGES.mentions = () => `<section class="bloc texte"><h1>Mentions légales</h1><h2>Vendeur</h2><p>${trou(L().raison, "nom et prénom ou société")}, ${trou(L().statut, "statut, par exemple entrepreneur individuel")}<br>Adresse : ${trou(L().adresse, "adresse")}<br>SIRET : ${trou(L().siret, "SIRET")}<br>E-mail : ${trou(S.reglages.email, "e-mail")}<br>Téléphone : ${trou(L().tel, "téléphone")}<br>${esc(L().tva || "TVA non applicable, article 293 B du CGI")}</p><h2>Hébergement</h2><p>Site : Cloudflare, Inc., 101 Townsend St, San Francisco, CA 94107, États-Unis. Base de données : Supabase.</p><h2>Marques</h2><p>Boutique indépendante, ni affiliée ni approuvée par Bandai, Toei Animation, Shueisha ou Bird Studio. Dragon Ball et les noms des cartes appartiennent à leurs propriétaires.</p></section>`;
PAGES.cgv = () => `<section class="bloc texte"><h1>Conditions de vente</h1><h2>Produits et prix</h2><p>Les articles sont vendus dans la limite du stock. L'état et la langue sont indiqués sur chaque fiche. Les prix sont en euros, livraison en plus, et le total est affiché avant de commander. ${esc(L().tva || "TVA non applicable, article 293 B du CGI")}.</p><h2>Commande et paiement</h2><p>Le bouton « Commander et payer » vaut engagement de paiement. Une commande non payée est annulée automatiquement, après 2 heures par carte et 5 jours par PayPal ou virement.</p><h2>Livraison</h2><p>La commande part sous ${esc(L().delai || "3 jours ouvrés")} après le paiement, à l'adresse indiquée. Sans livraison dans les 30 jours, tu peux demander l'annulation et le remboursement.</p><h2>Droit de rétractation</h2><p>Tu as 14 jours après la réception pour changer d'avis, sans te justifier, depuis <a href="#compte">ton compte</a>, la page <a href="#suivi">Suivre une commande</a> ou par e-mail. Tu renvoies l'article dans les 14 jours suivants. Le remboursement comprend le prix et la livraison standard. Les frais de retour sont à ta charge. Un article abîmé ou ouvert peut être remboursé en partie.</p><h2>Garanties</h2><p>Le vendeur répond des défauts de conformité (articles L. 217-3 et suivants du Code de la consommation, deux ans après la livraison) et des vices cachés (articles 1641 et suivants du Code civil).</p><h2>Litiges</h2><p>Écris d'abord à ${trou(S.reglages.email, "e-mail")}. Sans solution, tu peux saisir gratuitement le médiateur : ${trou(L().mediateur, "nom et site du médiateur de la consommation")}. Le droit français s'applique.</p></section>`;
PAGES.confidentialite = () => `<section class="bloc texte"><h1>Données personnelles</h1><p style="margin-top:18px">Ton nom, ton adresse, ton e-mail et ton téléphone servent uniquement à préparer, livrer et suivre ta commande. Ils sont conservés chez Supabase. Le paiement par carte se fait chez Stripe : le numéro de carte n'arrive jamais sur ce site.</p><p>Les commandes sont gardées 10 ans pour la comptabilité. Tu peux demander à voir, corriger ou effacer tes données à ${trou(S.reglages.email, "e-mail")}, et saisir la CNIL si besoin.</p><p>Si tu crées un compte, ton adresse e-mail et ton mot de passe (chiffré) servent à te connecter à cette boutique seulement. Tu peux le supprimer toi-même depuis « Compte » : tes commandes restent gardées pour la comptabilité.</p><p>Ce site n'utilise ni publicité ni cookie de suivi. Le panier est gardé dans ton navigateur.</p></section>`;

/* ---------- Affichage et actions ---------- */
function rendre() {
  const lien = /^#mdp-([0-9a-z]+)$/i.exec(location.hash); if (lien) { S.jetonMdp = lien[1]; history.replaceState(null, "", location.pathname + "#compte"); }
  const h = decodeURIComponent(location.hash.slice(1)) || "accueil", p = h.startsWith("p-") ? "p" : h.startsWith("gestion") ? "gestion" : PAGES[h] ? h : "accueil";
  if ($("#panier").open) $("#panier").close();
  $("#vue").innerHTML = PAGES[p](p === "p" ? h.slice(2) : h.slice(8));
  $$("header nav a").forEach(a => { const ici = a.hash === "#" + (({ p: "catalogue", suivi: "compte", merci: "compte" }[p] || p)); ici ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"); });
  document.title = `${$("h1")?.textContent || "Boutique"} | ${S.reglages.nom || "Boutique"}`;
}
function cadre() {
  const R = S.reglages, a = [API.demo && "Démonstration : articles et prix d'exemple", R.annonce].filter(Boolean).join(". ");
  $("#marque").textContent = R.nom || "Boutique";  $("#annonce").textContent = a; $("#annonce").hidden = !a;
  $("#pied").innerHTML = `<div><a href="#suivi">Suivre une commande</a><a href="#cgv">Conditions de vente</a><a href="#mentions">Mentions légales</a><a href="#confidentialite">Données personnelles</a><a href="#gestion">Gestion</a></div><p>Boutique indépendante, non affiliée à Bandai ni aux ayants droit de Dragon Ball.</p>`;
}
async function recharger() { const d = await API.charger(); S.produits = d.produits; S.reglages = d.reglages; cadre(); dessinerPanier(); }

document.addEventListener("click", async e => {
  const b = e.target.closest("button,a"); if (!b) return; const d = b.dataset;
  if (d.retour) S.retour = true;
  if (d.rayon) { S.filtres = { ...S.filtres, q: "", type: d.rayon, ext: "", rar: "" }; location.hash = "catalogue"; }
  else if (b.id === "ouvrir-panier") $("#panier").showModal();
  else if ("fermer" in d) $("#panier").close();
  else if (d.ajout) { if (changer(d.ajout, 1) && !$("#panier").open) $("#panier").showModal(); }
  else if (d.plus) changer(d.plus, 1);
  else if (d.moins) changer(d.moins, -1);
  else if (d.retirer) changer(d.retirer, -1e6);
  else if (d.photo) $("#grande").innerHTML = visuel(article(d.de), +d.photo);
  else if (b.id === "plus") { S.combien += 48; resultats(); }
  else if (b.id === "appliquer") { const v = $("#c-code").value; if (!v.trim()) { S.code = null; return recap(); } try { S.code = await API.remise(v, sousTotal()); dire(S.code ? `Code appliqué : −${S.code.pourcent} %` : "Ce code n'est pas valable pour ce panier."); recap(); } catch (x) { dire(x.message); } }
  else if (b.classList.contains("payer-carte")) { b.disabled = true; try { location.href = await API.payerCarte(d.n, d.j); } catch (x) { dire(x.message); b.disabled = false; } }
  else if (d.compte) { S.compteNeuf = d.compte === "1"; rendre(); }
  else if (b.id === "oubli-client") { const m = $("#k-mail"); if (!m.value.trim() || !m.checkValidity()) { dire("Écris d'abord ton adresse e-mail."); return m.focus(); } b.disabled = true; try { await API.oubliClient(m.value.trim().toLowerCase()); b.parentElement.innerHTML = "Demande reçue. Si un compte existe avec cette adresse, tu recevras un lien par e-mail. Il est envoyé à la main, ça peut prendre quelques heures."; } catch (x) { dire(x.message); b.disabled = false; } }
  else if (b.id === "sortir-client") { API.deconnexionClient(); S.mes = null; S.compteNeuf = false; rendre(); dire("Tu es déconnecté"); }
  else if (b.classList.contains("retracter")) { b.disabled = true; try { const c = await API.retracter(d.n, d.e); if ($("#mes")) { S.mes = await API.mesCommandes(); montrerCompte(); } else montrerSuivi(c, d.e); } catch (x) { dire(x.message); b.disabled = false; } }
});
$("#panier").addEventListener("click", e => { if (e.target.id === "panier" && e.clientX < e.target.getBoundingClientRect().left) e.target.close(); });
document.addEventListener("input", e => {
  if (e.target.dataset.filtre) { S.filtres[e.target.dataset.filtre] = e.target.value; S.combien = 48; resultats(); }
  const f = e.target.closest("#form-commande"); if (f) { const v = Object.fromEntries(new FormData(f)); brouillon.ecrire(v); recap(); }
});
document.addEventListener("submit", async e => {
  if (e.target.id === "chercher") { e.preventDefault(); S.filtres = { q: $("#h-q").value, type: "", ext: "", rar: "", tri: "recent" }; location.hash = "catalogue"; }
  if (e.target.id === "form-commande") {
    e.preventDefault(); const f = e.target, v = Object.fromEntries(new FormData(f)), b = $("aside button:last-child", f), err = $("#err"); b.disabled = true; err.hidden = true;
    try {
      const c = await API.commander({ client: v, livraison: v.livraison, paiement: v.paiement, code: S.code?.code || "", lignes: lignes().map(l => ({ id: l.id, qte: l.qte })) });
      S.derniere = c; S.mes = null; API.garde.ecrire("cr-derniere", c); S.panier = []; S.code = null; API.garde.ecrire("cr-panier", []);
      if (v.paiement === "carte") try { const u = await API.payerCarte(c.numero, c.jeton); location.hash = "merci"; location.href = u; return; } catch (x) { dire(x.message); }
      await recharger().catch(() => {}); location.hash = "merci";
    } catch (x) { err.textContent = x.message; err.hidden = false; b.disabled = false; recharger().then(recap).catch(() => {}); }
  }
  if (["form-client", "form-inscription", "form-rattacher", "form-mdp", "form-mdp-lien", "form-supprimer"].includes(e.target.id)) {
    e.preventDefault(); const f = e.target, b = $("button:not([type])", f); b.disabled = true;
    try {
      if (f.m2 && f.m1.value !== f.m2.value) throw new Error("Les deux mots de passe sont différents.");
      if (f.id === "form-mdp") { await API.changerMdpClient(f.m0.value, f.m1.value); f.reset(); f.closest("details").open = false; b.disabled = false; return dire("Mot de passe changé. Tes autres appareils sont déconnectés."); }
      if (f.id === "form-mdp-lien") { await API.nouveauMdpClient(S.jetonMdp, f.m1.value); S.jetonMdp = null; S.mes = null; rendre(); return dire("Mot de passe enregistré, tu es connecté"); }
      if (f.id === "form-supprimer") { await API.supprimerCompte(f.m0.value); S.mes = null; S.compteNeuf = false; rendre(); return dire("Ton compte est supprimé"); }
      if (f.id === "form-rattacher") { await API.rattacher($("#r-num").value, $("#r-mail").value); S.mes = await API.mesCommandes(); f.reset(); montrerCompte(); dire("Commande ajoutée à ton compte"); b.disabled = false; return; }
      const mail = f.mail.value.trim(), neuf = f.id === "form-inscription";
      await (neuf ? API.inscription : API.connexionClient)(mail, f.mdp.value);
      S.mes = null;
      if (f.dataset.n) await API.rattacher(f.dataset.n, f.dataset.e).catch(() => {});
      dire(neuf ? "Compte créé, bienvenue !" : "Tu es connecté");
      const vers = S.retour && lignes().length ? "commande" : "compte"; S.retour = false; if (location.hash === "#" + vers) rendre(); else location.hash = vers;
    } catch (x) { dire(x.message); b.disabled = false; }
  }
  if (e.target.id === "form-suivi") { e.preventDefault(); const m = $("#s-mail").value; try { const c = await API.suivi($("#s-num").value, m); if (c) montrerSuivi(c, m); else $("#res-suivi").innerHTML = `<p class="erreur">Aucune commande avec ce numéro et cette adresse. Vérifie les deux.</p>`; } catch (x) { dire(x.message); } }
});
addEventListener("hashchange", () => { rendre(); scrollTo(0, 0); $("#vue").focus({ preventScroll: true }); });
addEventListener("DOMContentLoaded", async () => {
  G.retour = API.retourLien();
  $("#vue").innerHTML = `<section class="bloc vide">Chargement de la boutique…</section>`;
  try { await recharger(); rendre(); } catch (e) { console.error(e); cadre(); $("#vue").innerHTML = `<section class="bloc"><h1>La boutique ne répond pas</h1><p class="vide">Vérifie ta connexion, puis recharge la page.</p></section>`; }
});
