// Paiement par carte (Stripe). À coller dans Supabase > Edge Functions, sous le nom « bq-paiement »,
// avec l'option « Verify JWT » désactivée. Secrets à créer : STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, SITE_URL.
const env = (k: string) => Deno.env.get(k) ?? "";
const cors = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization, apikey, content-type" };
const rep = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });

function cleServeur() {
  try { const k = JSON.parse(env("SUPABASE_SECRET_KEYS")); return k.default ?? Object.values(k)[0]; } catch { return env("SUPABASE_SERVICE_ROLE_KEY"); }
}
async function base(chemin: string, method = "GET", body?: unknown) {
  const cle = cleServeur() as string;
  const h: Record<string, string> = { apikey: cle, "Content-Type": "application/json" };
  if (cle.startsWith("eyJ")) h.Authorization = `Bearer ${cle}`;
  const r = await fetch(`${env("SUPABASE_URL")}/rest/v1/${chemin}`, { method, headers: h, body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) throw new Error(await r.text());
  const t = await r.text();
  return t ? JSON.parse(t) : null;
}

export async function signatureValide(corps: string, entete: string, secret: string, maintenant = Date.now() / 1000) {
  const p = entete.split(",").map((x) => x.split("="));
  const t = p.find(([k]) => k === "t")?.[1] ?? "";
  if (!secret || !t || Math.abs(maintenant - Number(t)) > 300) return false;
  const cle = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["verify"]);
  for (const [k, v] of p) {
    if (k !== "v1" || !/^[0-9a-f]{64}$/.test(v)) continue;
    const octets = new Uint8Array(v.match(/../g)!.map((h) => parseInt(h, 16)));
    if (await crypto.subtle.verify("HMAC", cle, octets, new TextEncoder().encode(`${t}.${corps}`))) return true;
  }
  return false;
}

export async function traiter(req: Request): Promise<Response> {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return rep({ erreur: "Méthode refusée" }, 405);
  const corps = await req.text();
  try {
    const sig = req.headers.get("stripe-signature");
    if (sig) {
      if (!(await signatureValide(corps, sig, env("STRIPE_WEBHOOK_SECRET")))) return rep({ erreur: "Signature refusée" }, 400);
      const ev = JSON.parse(corps), s = ev.data?.object;
      if (/^checkout\.session\.(completed|async_payment_succeeded)$/.test(ev.type) && s.payment_status === "paid" && s.currency === "eur" && s.metadata?.commande)
        await base("rpc/bq_payee", "POST", { p_id: s.metadata.commande, p_total: s.amount_total });
      return rep({ recu: true });
    }
    const { numero, jeton } = JSON.parse(corps);
    const [c] = await base(`bq_commandes?numero=eq.${encodeURIComponent(numero)}&jeton=eq.${encodeURIComponent(jeton)}&select=*`);
    if (!c || c.statut !== "attente" || c.paiement !== "carte") return rep({ erreur: "Cette commande ne peut plus être payée." }, 400);
    const site = env("SITE_URL").replace(/\/$/, "");
    const f = new URLSearchParams({
      mode: "payment", customer_email: c.email, success_url: `${site}/#merci`, cancel_url: `${site}/#merci`, locale: "fr",
      expires_at: String(Math.floor(Date.now() / 1000) + 31 * 60), "metadata[commande]": c.id,
      "line_items[0][quantity]": "1", "line_items[0][price_data][currency]": "eur", "line_items[0][price_data][unit_amount]": String(c.total),
      "line_items[0][price_data][product_data][name]": `Commande ${c.numero}`,
      "line_items[0][price_data][product_data][description]": c.lignes.map((l: { qte: number; nom: string }) => `${l.qte} × ${l.nom}`).join(", ").slice(0, 400),
    });
    const r = await fetch("https://api.stripe.com/v1/checkout/sessions", { method: "POST", headers: { Authorization: `Bearer ${env("STRIPE_SECRET_KEY")}`, "Content-Type": "application/x-www-form-urlencoded" }, body: f });
    const s = await r.json();
    if (!r.ok) { console.error(s.error?.message); return rep({ erreur: "Le paiement par carte est indisponible pour le moment." }, 502); }
    await base(`bq_commandes?id=eq.${c.id}`, "PATCH", { session: s.id, maj_le: new Date().toISOString() });
    return rep({ url: s.url });
  } catch (e) { console.error(e); return rep({ erreur: "Le paiement par carte est indisponible pour le moment." }, 500); }
}
Deno.serve(traiter);
