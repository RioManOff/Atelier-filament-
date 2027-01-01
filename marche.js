"use strict";
// Marché entre membres : annonces, recherche, messages.
(() => {
  let annonces = null, messages = null, photo = "", verso = "", q = "", etat = "", erreur = "";
  const ETATS = ["Neuf", "Near Mint", "Bon", "Usé"];
  const session = () => API.garde.lire("cr-client-compte", null)?.session || null;
  async function rpc(action, p = {}) {
    const { url, cle } = window.CONFIG;
    const r = await fetch(url + "/rest/v1/rpc/bq_marche", { method: "POST", headers: { apikey: cle, "Content-Type": "application/json" }, body: JSON.stringify({ p_action: action, p_session: session(), p }) });
    const d = await r.json().catch(() => null);
    if (!r.ok || d?.erreur) throw new Error(d?.erreur || "La marketplace ne répond pas. Vérifie que 4-marche.sql est installé.");
    return d;
  }
  const ici = () => location.hash.startsWith("#marche");
  const charger = () => rpc("liste").then(d => { annonces = d; erreur = ""; }).catch(e => { annonces = []; erreur = e.message; }).then(() => ici() && rendre());
  const options = (choisi, vide) => (vide ? `<option value="">${vide}</option>` : "") + ETATS.map(e => `<option${e === choisi ? " selected" : ""}>${e}</option>`).join("");
  const carte = a => `<li><button type="button" class="m-carte" data-voir="${esc(a.id)}"><img src="${esc(urlSure(a.photo))}" alt="" loading="lazy"><b>${euros(a.prix)}</b><span>${esc(a.titre)}</span><small>${a.vendue ? "Vendue" : esc(a.etat)}</small></button></li>`;
  function grille() {
    const l = (annonces || []).filter(a => (!etat || a.etat === etat) && (a.titre + " " + a.description).toLowerCase().includes(q.toLowerCase()));
    return !annonces ? "<li>Chargement des annonces…</li>" : l.map(carte).join("") || "<li>Aucune annonce pour l’instant. Mets la première carte en vente.</li>";
  }
  PAGES.marche = () => {
    document.body.append($("#toast"));
    if (!annonces) charger();
    return `<section class="m-page"><h1>Marketplace</h1><p>Achète et vends des cartes entre membres. Le paiement et l’envoi se règlent entre vous : la boutique n’encaisse rien et ne garantit pas la vente.</p>
    ${erreur ? `<p><b>${esc(erreur)}</b></p>` : ""}
    <details><summary>Vendre une carte</summary>${session() ? `<form id="m-vendre"><p>Photographie ta propre carte, pas une image trouvée en ligne.</p><label>Photo du recto<input type="file" id="m-photo" accept="image/*" required></label><label>Photo du verso<input type="file" id="m-verso" accept="image/*" required></label><label>Titre<input name="titre" minlength="3" maxlength="80" required></label><label>Prix en euros<input name="prix" type="number" min="0.5" max="10000" step="0.01" required></label><label>État<select name="etat">${options()}</select></label><label>Ton pseudo<input name="pseudo" minlength="2" maxlength="30" required></label><label>Description<textarea name="description" maxlength="1000"></textarea></label><button>Publier l’annonce</button></form>` : `<p><a href="#compte">Connecte-toi</a> pour vendre une carte.</p>`}</details>
    ${session() ? `<button type="button" class="clair" data-boite>Mes messages</button>` : ""}
    <div class="m-filtres"><input id="m-q" type="search" placeholder="Chercher une carte" aria-label="Chercher une carte" value="${esc(q)}"><select id="m-etat" aria-label="État">${options(etat, "Tous les états")}</select></div>
    <ul class="m-grille">${grille()}</ul><dialog id="m-fiche"></dialog></section>`;
  };
  const ouvrir = html => { const d = $("#m-fiche"); document.body.append($("#toast")); d.innerHTML = `<button type="button" class="clair" data-fermer>Fermer</button>${html}`; if (!d.open) d.showModal(); };
  const repondre = (id, acheteur, libelle) => `<form class="m-msg" data-id="${esc(id)}" data-acheteur="${esc(acheteur || "")}"><textarea name="texte" maxlength="500" required aria-label="Message"></textarea><button>${libelle}</button></form>`;
  function fiche(a) {
    ouvrir(`<img src="${esc(urlSure(a.photo))}" alt="${esc(a.titre)}, recto">${a.verso ? `<img src="${esc(urlSure(a.verso))}" alt="Verso">` : ""}<h2>${esc(a.titre)}</h2><p><b>${euros(a.prix)}</b>, ${esc(a.etat)}, vendu par ${esc(a.pseudo)}</p><p>${esc(a.description)}</p>${
      a.a_moi ? `${a.vendue ? "" : `<button type="button" data-action="vendue" data-id="${esc(a.id)}">Marquer comme vendue</button> `}<button type="button" class="clair" data-action="supprimer" data-id="${esc(a.id)}">Supprimer l’annonce</button>`
      : session() ? `${repondre(a.id, "", "Envoyer au vendeur")}<button type="button" class="lien" data-action="signaler" data-id="${esc(a.id)}">Signaler l’annonce</button>` : `<p><a href="#compte">Connecte-toi</a> pour écrire au vendeur.</p>`}`);
  }
  async function boite() {
    messages = await rpc("messages");
    const fils = {};
    messages.forEach(m => (fils[m.annonce + m.acheteur] ||= []).push(m));
    ouvrir(`<h2>Mes messages</h2>` + (Object.values(fils).map(f => `<h3>${esc(f[0].titre)}</h3>${f.map(m => `<p><b>${m.a_moi ? "Toi" : m.je_vends ? "Acheteur" : "Vendeur"} :</b> ${esc(m.texte)}</p>`).join("")}${repondre(f[0].annonce, f[0].acheteur, "Répondre")}`).join("") || "<p>Aucun message pour l’instant.</p>"));
  }
  // Réduit la photo avant l'envoi (900 px, JPEG).
  async function reduire(f) {
    const img = await createImageBitmap(f), k = Math.min(1, 900 / Math.max(img.width, img.height)), c = document.createElement("canvas");
    c.width = img.width * k; c.height = img.height * k; c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    for (let qualite = .8; qualite > .2; qualite -= .15) { const u = c.toDataURL("image/jpeg", qualite); if (u.length <= 250000) return u; }
    throw new Error("Photo trop lourde, choisis-en une autre.");
  }
  document.addEventListener("input", e => { if (e.target.id === "m-q") q = e.target.value; else if (e.target.id === "m-etat") etat = e.target.value; else return; $(".m-grille").innerHTML = grille(); });
  document.addEventListener("change", e => {
    const id = e.target.id, f = e.target.files?.[0]; if ((id !== "m-photo" && id !== "m-verso") || !f) return;
    const garder = u => id === "m-photo" ? photo = u : verso = u;
    garder(""); reduire(f).then(garder).catch(() => dire("Cette photo ne peut pas être lue."));
  });
  document.addEventListener("click", async e => {
    const b = e.target.closest(".m-page button"); if (!b) return; const d = b.dataset;
    try {
      if ("fermer" in d) $("#m-fiche").close();
      else if (d.voir) fiche(annonces.find(a => a.id === d.voir));
      else if ("boite" in d) await boite();
      else if (d.action) { await rpc(d.action, { id: d.id }); $("#m-fiche").close(); dire({ vendue: "Annonce marquée vendue", supprimer: "Annonce supprimée", signaler: "Annonce signalée" }[d.action]); await charger(); }
    } catch (x) { dire(x.message); }
  });
  document.addEventListener("submit", async e => {
    const f = e.target; if (f.id !== "m-vendre" && !f.matches(".m-msg")) return;
    e.preventDefault(); const v = Object.fromEntries(new FormData(f));
    try {
      if (f.id === "m-vendre") {
        if (!photo || !verso) return dire("Les photos se préparent, réessaie dans un instant.");
        await rpc("publier", { ...v, prix: Math.round(v.prix * 100), photo, verso }); photo = verso = ""; dire("Annonce publiée"); await charger();
      } else { await rpc("message", { ...v, id: f.dataset.id, acheteur: f.dataset.acheteur || null }); f.reset(); dire("Message envoyé"); }
    } catch (x) { dire(x.message); }
  });
})();
