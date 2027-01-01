// Supabase Edge Function: bq-sendcloud
// Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY (ou SUPABASE_SECRET_KEYS),
// SENDCLOUD_PUBLIC_KEY, SENDCLOUD_SECRET_KEY. Verify JWT peut rester désactivé : bq_est_gerant est contrôlé ici.
const env = (k: string) => (Deno.env.get(k) ?? "").trim();
const cors = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization, apikey, content-type", "Access-Control-Allow-Methods": "POST, OPTIONS" };
const rep = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });
const PAYS: Record<string, string> = { France: "FR", Belgique: "BE", Luxembourg: "LU", Suisse: "CH" };
function cleServeur(): string {
  try { const k = JSON.parse(env("SUPABASE_SECRET_KEYS")); return String(k.default ?? Object.values(k)[0]); }
  catch { return env("SUPABASE_SERVICE_ROLE_KEY"); }
}
function headersDB() { const key = cleServeur(); return { apikey: key, Authorization: `Bearer ${key}`, "Content-Type": "application/json" }; }
async function dbCommande(id: string) {
  const r = await fetch(`${env("SUPABASE_URL")}/rest/v1/bq_commandes?id=eq.${encodeURIComponent(id)}&select=*`, { headers: headersDB() });
  if (!r.ok) throw new Error(`Lecture Supabase impossible (${r.status}).`);
  return (await r.json())[0];
}
async function dbMaj(id: string, values: Record<string, unknown>) {
  const r = await fetch(`${env("SUPABASE_URL")}/rest/v1/bq_commandes?id=eq.${encodeURIComponent(id)}`, { method: "PATCH", headers: { ...headersDB(), Prefer: "return=minimal" }, body: JSON.stringify(values) });
  if (!r.ok) throw new Error(`Enregistrement Supabase impossible (${r.status}): ${(await r.text()).slice(0, 250)}`);
}
async function sc(path: string, body?: unknown, method?: string) {
  const auth = "Basic " + btoa(`${env("SENDCLOUD_PUBLIC_KEY")}:${env("SENDCLOUD_SECRET_KEY")}`);
  const r = await fetch(`https://panel.sendcloud.sc/api/v3/${path}`, { method: method ?? (body ? "POST" : "GET"), headers: { Authorization: auth, "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  const raw = await r.text(); let data: any = null; try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  if (!r.ok) throw new Error(`Sendcloud (${r.status}) : ${typeof data === "string" ? data : JSON.stringify(data).slice(0, 350)}`);
  return data;
}
Deno.serve(async req => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return rep({ erreur: "Méthode refusée." }, 405);
  try {
    const body = await req.json(); const id = String(body.id ?? ""); const action = String(body.action ?? "expedier");
    if (action === "cle") {
      const key = env("SENDCLOUD_PUBLIC_KEY");
      if (!/^[0-9a-f-]{36}$/i.test(key)) return rep({ erreur: "Clé publique Sendcloud invalide." }, 500);
      return rep({ cle: key });
    }
    const auth = await fetch(`${env("SUPABASE_URL")}/rest/v1/rpc/bq_est_gerant`, { method: "POST", headers: { apikey: req.headers.get("apikey") ?? "", Authorization: req.headers.get("authorization") ?? "", "Content-Type": "application/json" }, body: "{}" });
    if (!auth.ok || await auth.json() !== true) return rep({ erreur: "Réservé au gérant." }, 403);
    if (!id) return rep({ erreur: "Identifiant de commande manquant." }, 400);
    const c = await dbCommande(id);
    if (!c) return rep({ erreur: "Commande introuvable." }, 404);
    if (!['payee', 'expediee'].includes(c.statut)) return rep({ erreur: "Seule une commande payée peut être expédiée." }, 400);
    if (c.sendcloud_parcel_id) return rep({ erreur: "Un colis Sendcloud existe déjà pour cette commande. Aucun doublon créé.", deja_expedie: true, suivi: c.suivi ?? "" }, 409);
    const code = String(body.shipping_option_code ?? "").trim();
    if (!code || code.length > 120) return rep({ erreur: "Code de livraison Sendcloud manquant. Renseigne le code de l'option activée dans Sendcloud." }, 400);
    const k = c.client ?? {}; const pays = PAYS[k.pays] ?? "FR";
    const integRes = await sc("integrations"); const integrations = integRes?.data ?? integRes?.results ?? integRes ?? [];
    const integration = integrations.find((x: any) => (x.type ?? x.system) === "api");
    if (!integration?.id) return rep({ erreur: "Aucune intégration API trouvée dans Sendcloud." }, 400);
    // Crée l'ordre commercial dans Sendcloud avant de demander l'étiquette.
    const money = (n: number) => ({ value: Number(n / 100).toFixed(2), currency: "EUR" });
    await sc("orders", [{ order_id: c.id, order_number: c.numero, order_details: { integration: { id: integration.id }, status: { code: "paid", message: "Payée" }, order_created_at: c.cree_le, order_items: (c.lignes ?? []).map((l: any) => ({ name: l.nom, quantity: l.qte, unit_price: money(l.prix), total_price: money(l.prix * l.qte) })) }, payment_details: { total_price: money(c.total), status: { code: "paid", message: "Payée" } }, customer_details: { name: k.nom, email: c.email, phone_number: k.tel || undefined }, shipping_address: { name: k.nom, address_line_1: k.rue, postal_code: k.cp, city: k.ville, country_code: pays, email: c.email, phone_number: k.tel || undefined }, ...(k.point_id ? { service_point_details: { id: String(k.point_id) } } : {}) }]);
    // L'API Orders demande un court délai de préparation avant la création du label.
    await new Promise(resolve => setTimeout(resolve, 1800));
    const label = await sc("orders/create-label-sync", { integration_id: integration.id, sender_address_id: 977042, label_details: { mime_type: "application/pdf", dpi: 72 }, order: { order_id: c.id }, ship_with: { shipping_option_code: code } });
    const data = label?.data ?? label; const parcel = data?.parcel ?? data?.parcels?.[0] ?? data;
    const parcelId = parcel?.id ?? data?.parcel_id ?? null;
    const tracking = parcel?.tracking_number ?? data?.tracking_number ?? "";
    const file = data?.label?.file ?? parcel?.label?.file ?? data?.label_file ?? null;
    if (!file) throw new Error("Sendcloud a répondu sans fichier PDF d'étiquette. Vérifie l'option transporteur et l'adresse expéditeur dans Sendcloud.");
    await dbMaj(id, { sendcloud_parcel_id: parcelId ? String(parcelId) : null, sendcloud_shipping_option_code: code, sendcloud_label_created_at: new Date().toISOString(), suivi: tracking, sendcloud_tracking_url: parcel?.tracking_url ?? data?.tracking_url ?? null, statut: "expediee", maj_le: new Date().toISOString() });
    return rep({ ok: true, numero: c.numero, suivi: tracking, label_base64: file, mime_type: data?.label?.mime_type ?? "application/pdf" });
  } catch (e) { console.error(e); return rep({ erreur: e instanceof Error ? e.message : "Erreur Sendcloud." }, 502); }
});
