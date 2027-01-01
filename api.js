"use strict";
// Toutes les données passent par ici : la vraie base Supabase, ou des exemples en mode démonstration.
const API = (() => {
  const { url, cle } = window.CONFIG || {};
  const garde = {
    lire(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
    ecrire(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch {} }
  };
  let demo = !url || !cle, jeton = garde.lire("cr-session", null);

  async function brut(chemin, o = {}) {
    const h = { apikey: cle, ...(o.json !== undefined && { "Content-Type": "application/json" }), ...(jeton && !o.public && { Authorization: "Bearer " + jeton.access_token }), ...o.headers };
    return fetch(url + chemin, { method: o.method || "GET", headers: h, body: o.json !== undefined ? JSON.stringify(o.json) : o.body });
  }
  let renouvele = null;
  function renouveler() {
    return renouvele ||= brut("/auth/v1/token?grant_type=refresh_token", { method: "POST", public: true, json: { refresh_token: jeton.refresh_token } })
      .then(async r => { jeton = r.ok ? await r.json() : null; garde.ecrire("cr-session", jeton); }).finally(() => { renouvele = null; });
  }
  async function appel(chemin, o = {}) {
    let r = await brut(chemin, o);
    if (r.status === 401 && jeton && !o.public) { await renouveler(); r = await brut(chemin, o); }
    const t = await r.text(); let d = null; try { d = t ? JSON.parse(t) : null; } catch {}
    if (!r.ok) { const e = new Error(d?.message || d?.msg || d?.error_description || d?.erreur || "La boutique ne répond pas. Vérifie ta connexion."); e.code = d?.code; e.statut = r.status; throw e; }
    return d;
  }
  let cc = garde.lire("cr-client-compte", null);
  const entrer = c => { cc = c; garde.ecrire("cr-client-compte", c); };
  async function rpcC(n, json) { const r = await appel("/rest/v1/rpc/bq_client_" + n, { method: "POST", json, public: true }); if (r?.erreur) throw new Error(r.erreur); return r; }
  const rpc = (n, json) => appel("/rest/v1/rpc/" + n, { method: "POST", json });

  /* ---------- Démonstration ---------- */
  const ex = (numero, nom, rarete, prix, stock, plus = {}) => ({ id: "demo-" + numero.toLowerCase().replace(/[^a-z0-9]/g, "-"), numero, nom, rarete, prix, stock, type: "Carte", extension: numero.split("-")[0], etat: "Near Mint", langue: "Japonais", ancien_prix: null, photos: [], visible: true, vedette: false, description: "Carte envoyée sous sleeve, dans une enveloppe protégée.", ...plus });
  const D = {
    produits: [
      ex("FB11-036_ALT", "Trunks : Futur", "SR", 8900, 1, { vedette: true, description: "Version alternative.\nEnvoyée sous sleeve et toploader, dans une enveloppe protégée." }),
      ex("FB11-032_ALT", "Son Gohan : Futur", "R", 1090, 2, { vedette: true, description: "Version alternative.\nEnvoyée sous sleeve, dans une enveloppe protégée." }),
      ex("FB11-003", "Great Saiyaman 2", "R", 100, 6, { vedette: true }),
      ex("FB01-001_ALT", "Son Goku", "L", 1200, 1, { vedette: true, ancien_prix: 1500 }),
      ex("BT1-004", "Champa, la Terreur dévastatrice", "SR", 150, 3, { vedette: true, langue: "Français", etat: "Excellent" }),
      ex("BT1-011-SPR", "Lightning-fast Hit", "SPR", 3900, 1, { langue: "Français" }),
      ex("FB01-booster", "Booster FB01 Awakened Pulse", "", 450, 12, { type: "Booster", numero: "", etat: "Neuf, scellé", description: "Un booster neuf et scellé." }),
      ex("FB11-display", "Display FB11 Brightness of Hope", "", 8900, 2, { type: "Display", numero: "", etat: "Neuf, scellé", description: "Un display neuf et scellé." }),
      ex("BT22-lot", "Lot de 50 cartes BT22", "", 990, 4, { type: "Lot", numero: "", langue: "Français", description: "50 cartes communes et peu communes, sans double." })
    ],
    commandes: [], client: null, clients: [{ id: "k1", email: "paul@exemple.fr", cree_le: "2026-12-28T10:00:00Z", oubli_le: "2026-12-30T18:00:00Z", commandes: 2 }], codes: [{ code: "BIENVENUE", pourcent: 10, minimum: 2000, actif: true }],
    prive: { paypal: "", virement: "IBAN d'exemple\nIndique ton numéro de commande dans le libellé.", discord: "" },
    reglages: { nom: "L'Appel des Cartes", annonce: "", email: "", paiements: ["virement"], legal: {}, livraisons: [
      { id: "lettre", nom: "Lettre suivie", detail: "Cartes à l'unité", prix: 350, offert_des: 5000, adresse: true },
      { id: "colis", nom: "Colissimo", detail: "Boosters, displays et lots", prix: 750, offert_des: 10000, adresse: true }] }
  };
  const copie = x => JSON.parse(JSON.stringify(x)), erreur = m => { throw new Error(m); };
  const vue = c => ({ ...copie(c), payer: c.statut === "attente" ? { paypal: c.paiement === "paypal" ? D.prive.paypal : null, virement: c.paiement === "virement" ? D.prive.virement : null } : null });
  const trouve = (n, e) => D.commandes.find(c => c.numero === n.trim().toUpperCase() && c.email === e.trim().toLowerCase());
  const SIMU = {
    remise: (code, st) => copie(D.codes.find(c => c.code === code.trim().toUpperCase() && c.actif && st >= c.minimum) || null),
    commander(p) {
      const lignes = p.lignes.map(l => { const a = D.produits.find(x => x.id === l.id && x.visible) || erreur("Un article de ton panier n'est plus en vente."); if (a.stock < l.qte) erreur(`${a.nom} : il en reste ${a.stock}.`); return { id: a.id, nom: a.nom, numero: a.numero, prix: a.prix, qte: l.qte }; });
      const st = lignes.reduce((s, l) => s + l.prix * l.qte, 0), r = p.code ? SIMU.remise(p.code, st) || erreur("Ce code promo n'est pas valable.") : null;
      const v = D.reglages.livraisons.find(x => x.id === p.livraison) || erreur("Choisis un mode de livraison."), remise = r ? Math.round(st * r.pourcent / 100) : 0;
      const port = v.offert_des && st - remise >= v.offert_des ? 0 : v.prix;
      lignes.forEach(l => { D.produits.find(x => x.id === l.id).stock -= l.qte; });
      const c = { id: "c" + Date.now(), numero: "C-" + (1001 + D.commandes.length), email: p.client.email.trim().toLowerCase(), client: p.client, lignes, sous_total: st, remise, port, total: st - remise + port, code: r?.code || null, livraison: v.nom, paiement: p.paiement, statut: "attente", suivi: "", note: "", retractation_le: null, cree_le: new Date().toISOString() };
      c.user = D.client; D.commandes.unshift(c); return vue(c);
    }
  };

  const A = {
    garde, get demo() { return demo; },
    async charger() {
      if (!demo) try {
        const [p, r] = await Promise.all([appel("/rest/v1/bq_produits?select=*&order=cree_le.desc"), appel("/rest/v1/bq_reglages?id=eq.1&select=data")]);
        return { produits: p, reglages: r[0]?.data || {} };
      } catch (e) {
        // Seul cas de repli : l'installation SQL n'a pas encore été faite.
        if (e.code === "PGRST205" || e.code === "42P01") demo = true; else throw e;
      }
      return copie({ produits: D.produits, reglages: D.reglages });
    },
    remise: async (code, st) => demo ? SIMU.remise(code, st) : rpc("bq_remise", { p_code: code, p_sous_total: st }),
    commander: async p => demo ? SIMU.commander(p) : cc ? rpcC("commander", { p, p_session: cc.session }) : rpc("bq_commander", { p }),
    suivi: async (n, e) => demo ? (trouve(n, e) ? vue(trouve(n, e)) : null) : rpc("bq_suivi", { p_numero: n, p_email: e }),
    async retracter(n, e) { if (!demo) return rpc("bq_retracter", { p_numero: n, p_email: e }); const c = trouve(n, e) || erreur("Commande introuvable."); c.retractation_le ||= new Date().toISOString(); return vue(c); },
    async payerCarte(numero, j) { if (demo) erreur("Le paiement par carte ne marche pas dans la démonstration."); return (await appel("/functions/v1/bq-paiement", { method: "POST", public: true, json: { numero, jeton: j } })).url; },

    async sendcloud(id, shipping_option_code) { if (demo) erreur("Sendcloud ne marche pas dans la démonstration."); return await appel("/functions/v1/bq-sendcloud", { method: "POST", json: { id, action: "expedier", shipping_option_code } }); },

    connecte: () => demo || !!jeton,
    /* Comptes clients : propres à la boutique, sans lien avec les comptes de l'appli ni avec la gestion */
    client: () => demo ? D.client : cc?.email ?? null,
    async connexionClient(email, mdp) { if (demo) { D.client = email; return; } entrer(await rpcC("connecter", { p_email: email, p_mdp: mdp })); },
    async inscription(email, mdp) { if (demo) { D.client = email; D.clients.unshift({ id: "k" + Date.now(), email, cree_le: new Date().toISOString(), oubli_le: null, commandes: 0 }); return; } entrer(await rpcC("inscrire", { p_email: email, p_mdp: mdp })); },
    deconnexionClient() { if (demo) { D.client = null; return; } const s = cc?.session; entrer(null); if (s) rpcC("sortir", { p_session: s }).catch(() => {}); },
    async mesCommandes() {
      if (demo) { const L = D.commandes.filter(c => c.user && c.user === D.client); return { commandes: L.map(vue), client: L[0]?.client || null }; }
      const r = await rpcC("commandes", { p_session: cc?.session }); if (r.expire) { entrer(null); erreur("Ta session a expiré : reconnecte-toi."); } return r;
    },
    async rattacher(n, e) { if (!demo) return rpcC("rattacher", { p_session: cc?.session, p_numero: n, p_email: e }); const c = trouve(n, e); if (!c || (c.user && c.user !== D.client)) erreur("Aucune commande libre avec ce numéro et cette adresse."); c.user = D.client; },
    async changerMdpClient(ancien, nouveau) { if (!demo) await rpcC("changer_mdp", { p_session: cc?.session, p_ancien: ancien, p_nouveau: nouveau }); },
    async supprimerCompte(mdp) { if (demo) { D.client = null; return; } await rpcC("supprimer", { p_session: cc?.session, p_mdp: mdp }); entrer(null); },
    async oubliClient(email) { if (demo) { const c = D.clients.find(x => x.email === email); if (c) c.oubli_le = new Date().toISOString(); return; } await rpcC("oubli", { p_email: email }); },
    async nouveauMdpClient(j, mdp) { if (demo) return; entrer(await rpcC("nouveau_mdp", { p_jeton: j, p_nouveau: mdp })); },
    lienClient: async id => demo ? "exemple" : rpc("bq_clients_lien", { p_id: id }),
    async connexion(email, password) { jeton = await appel("/auth/v1/token?grant_type=password", { method: "POST", public: true, json: { email, password } }); garde.ecrire("cr-session", jeton); },
    async oublie(email) { await appel("/auth/v1/recover?redirect_to=" + encodeURIComponent(location.origin + "/"), { method: "POST", public: true, json: { email } }); },
    // Retour du lien reçu par e-mail : la session arrive dans l'adresse, qu'on nettoie aussitôt
    retourLien() {
      const q = new URLSearchParams(location.hash.slice(1)); if (!q.get("access_token") && !q.get("error_description")) return null;
      history.replaceState(null, "", location.pathname + "#gestion");
      if (!q.get("access_token")) return "expire";
      if (q.get("type") !== "recovery") return null;
      jeton = { access_token: q.get("access_token"), refresh_token: q.get("refresh_token") }; return "nouveau";
    },
    async changerMdp(password) { await appel("/auth/v1/user", { method: "PUT", json: { password } }); garde.ecrire("cr-session", jeton); },
    deconnexion() { jeton = null; garde.ecrire("cr-session", null); },
    estGerant: async () => demo || rpc("bq_est_gerant", {}),
    async gestion() {
      if (demo) return copie({ commandes: D.commandes, codes: D.codes, prive: D.prive, clients: D.clients });
      const [commandes, codes, p, clients] = await Promise.all([appel("/rest/v1/bq_commandes?select=*&order=cree_le.desc&limit=500"), appel("/rest/v1/bq_codes?select=*&order=code"), appel("/rest/v1/bq_prive?id=eq.1&select=data"), rpc("bq_clients_liste", {})]);
      return { commandes, codes, clients, prive: p[0]?.data || {} };
    },
    async enregistrerProduit(p) {
      const { id, ...b } = p;
      if (demo) { const i = D.produits.findIndex(x => x.id === id); if (i >= 0) D.produits[i] = copie(p); else D.produits.unshift({ ...copie(b), id: "demo-" + Date.now() }); return; }
      await appel("/rest/v1/bq_produits" + (id ? "?id=eq." + id : ""), { method: id ? "PATCH" : "POST", json: b, headers: { Prefer: "return=minimal" } });
    },
    async supprimerProduit(id) { if (demo) { D.produits = D.produits.filter(p => p.id !== id); return; } await appel("/rest/v1/bq_produits?id=eq." + id, { method: "DELETE" }); },
    async envoyerPhoto(blob) {
      if (demo) return new Promise((ok, non) => { const f = new FileReader(); f.onload = () => ok(f.result); f.onerror = non; f.readAsDataURL(blob); });
      const nom = crypto.randomUUID() + (blob.type === "image/webp" ? ".webp" : ".jpg");
      await appel("/storage/v1/object/bq-photos/" + nom, { method: "POST", body: blob, headers: { "Content-Type": blob.type, "Cache-Control": "max-age=31536000" } });
      return url + "/storage/v1/object/public/bq-photos/" + nom;
    },
    async statut(id, statut, suivi, note) {
      if (!demo) return rpc("bq_statut", { p_id: id, p_statut: statut, p_suivi: suivi, p_note: note });
      const c = D.commandes.find(x => x.id === id);
      if (c.statut === "annulee" && statut !== "annulee") erreur("Une commande annulée ne peut pas être rouverte.");
      if (statut === "annulee" && c.statut !== "annulee") c.lignes.forEach(l => { const p = D.produits.find(x => x.id === l.id); if (p) p.stock += l.qte; });
      Object.assign(c, { statut, suivi, note });
    },
    async enregistrerCode(c) { if (demo) { D.codes = [...D.codes.filter(x => x.code !== c.code), c]; return; } await appel("/rest/v1/bq_codes?on_conflict=code", { method: "POST", json: c, headers: { Prefer: "resolution=merge-duplicates,return=minimal" } }); },
    async supprimerCode(code) { if (demo) { D.codes = D.codes.filter(x => x.code !== code); return; } await appel("/rest/v1/bq_codes?code=eq." + encodeURIComponent(code), { method: "DELETE" }); },
    async enregistrerReglages(reglages, prive) {
      if (demo) { D.reglages = copie(reglages); D.prive = copie(prive); return; }
      const o = d => ({ method: "PATCH", json: { data: d }, headers: { Prefer: "return=minimal" } });
      await appel("/rest/v1/bq_prive?id=eq.1", o(prive)); await appel("/rest/v1/bq_reglages?id=eq.1", o(reglages));
    }
  };
  return A;
})();
