-- BOUTIQUE : à coller une seule fois dans Supabase > SQL Editor, puis Run.
-- Tout commence par « bq_ » : c'est une boutique à part, rien de ton appli n'est modifié.
-- >>> Remplace l'adresse à la toute fin par celle de ton compte gérant. <<<

create table if not exists public.bq_gerants (user_id uuid primary key);
create table if not exists public.bq_produits (
  id uuid primary key default gen_random_uuid(),
  nom text not null, type text not null default 'Carte',
  extension text not null default '', numero text not null default '', rarete text not null default '',
  etat text not null default '', langue text not null default '', description text not null default '',
  prix int not null check (prix >= 0), ancien_prix int, stock int not null default 1 check (stock >= 0),
  photos jsonb not null default '[]', visible boolean not null default true, vedette boolean not null default false,
  cree_le timestamptz not null default now()
);
create table if not exists public.bq_codes (
  code text primary key check (code = upper(code)), pourcent int not null check (pourcent between 1 and 100),
  minimum int not null default 0, actif boolean not null default true
);
create table if not exists public.bq_reglages (id int primary key default 1 check (id = 1), data jsonb not null default '{}');
create table if not exists public.bq_prive (id int primary key default 1 check (id = 1), data jsonb not null default '{}');
create sequence if not exists public.bq_numero start 1001;
create table if not exists public.bq_commandes (
  id uuid primary key default gen_random_uuid(), numero text unique not null, jeton uuid not null default gen_random_uuid(),
  email text not null, client jsonb not null, lignes jsonb not null,
  sous_total int not null, remise int not null, port int not null, total int not null,
  code text, livraison text not null, paiement text not null,
  statut text not null default 'attente' check (statut in ('attente','payee','expediee','livree','annulee')),
  suivi text not null default '', note text not null default '', session text, retractation_le timestamptz,
  cree_le timestamptz not null default now(), maj_le timestamptz not null default now()
);
create index if not exists bq_commandes_email on public.bq_commandes (lower(email));

create or replace function public.bq_est_gerant() returns boolean language sql stable security definer set search_path = public, pg_temp
as $$ select exists (select 1 from bq_gerants where user_id = auth.uid()) $$;

alter table public.bq_gerants enable row level security;
alter table public.bq_produits enable row level security;
alter table public.bq_codes enable row level security;
alter table public.bq_reglages enable row level security;
alter table public.bq_prive enable row level security;
alter table public.bq_commandes enable row level security;

revoke all on public.bq_gerants, public.bq_produits, public.bq_codes, public.bq_reglages, public.bq_prive, public.bq_commandes from anon, authenticated;
revoke all on sequence public.bq_numero from anon, authenticated;
grant select on public.bq_produits, public.bq_reglages to anon, authenticated;
grant insert, update, delete on public.bq_produits, public.bq_codes to authenticated;
grant select on public.bq_codes, public.bq_prive, public.bq_commandes to authenticated;
grant update on public.bq_reglages, public.bq_prive to authenticated;
grant select, update on public.bq_commandes to service_role;

drop policy if exists bq_lire on public.bq_produits;
create policy bq_lire on public.bq_produits for select using (visible or public.bq_est_gerant());
drop policy if exists bq_gerer on public.bq_produits;
create policy bq_gerer on public.bq_produits for all to authenticated using (public.bq_est_gerant()) with check (public.bq_est_gerant());
drop policy if exists bq_gerer on public.bq_codes;
create policy bq_gerer on public.bq_codes for all to authenticated using (public.bq_est_gerant()) with check (public.bq_est_gerant());
drop policy if exists bq_lire on public.bq_reglages;
create policy bq_lire on public.bq_reglages for select using (true);
drop policy if exists bq_gerer on public.bq_reglages;
create policy bq_gerer on public.bq_reglages for update to authenticated using (public.bq_est_gerant()) with check (public.bq_est_gerant());
drop policy if exists bq_gerer on public.bq_prive;
create policy bq_gerer on public.bq_prive for all to authenticated using (public.bq_est_gerant()) with check (public.bq_est_gerant());
drop policy if exists bq_gerer on public.bq_commandes;
create policy bq_gerer on public.bq_commandes for select to authenticated using (public.bq_est_gerant());

-- Remet en vente les articles des commandes jamais payées (carte : 2 h, PayPal et virement : 5 jours)
create or replace function public.bq_liberer() returns void language plpgsql security definer set search_path = public, pg_temp as $$
declare c record;
begin
  for c in select id, lignes from bq_commandes where statut = 'attente'
    and maj_le < now() - case when paiement = 'carte' then interval '2 hours' else interval '5 days' end
    for update skip locked
  loop
    update bq_produits p set stock = p.stock + (l->>'qte')::int from jsonb_array_elements(c.lignes) l where p.id = (l->>'id')::uuid;
    update bq_commandes set statut = 'annulee', note = trim(note || ' Annulée automatiquement : non payée.'), maj_le = now() where id = c.id;
  end loop;
end $$;

-- Prévient sur Discord, sans donnée personnelle du client
create or replace function public.bq_prevenir(texte text) returns void language plpgsql security definer set search_path = public, pg_temp as $$
declare u text;
begin
  select data->>'discord' into u from bq_prive where id = 1;
  if u like 'https://discord.com/api/webhooks/%' then
    perform net.http_post(url := u, body := jsonb_build_object('content', left(texte, 1800), 'allowed_mentions', jsonb_build_object('parse', '[]'::jsonb)));
  end if;
exception when others then null;
end $$;

create or replace function public.bq_remise(p_code text, p_sous_total int) returns jsonb language sql stable security definer set search_path = public, pg_temp as $$
  select jsonb_build_object('code', code, 'pourcent', pourcent, 'minimum', minimum) from bq_codes where code = upper(trim(p_code)) and actif and p_sous_total >= minimum $$;

-- Les prix, le stock, le port et la remise sont toujours recalculés ici : le navigateur ne décide de rien.
create or replace function public.bq_commander(p jsonb) returns jsonb language plpgsql security definer set search_path = public, pg_temp as $$
declare
  r jsonb; c jsonb := p->'client'; v jsonb; l record; a bq_produits; articles jsonb := '[]'; st int := 0; rem int := 0; fp int; pct int;
  mail text := lower(trim(coalesce(c->>'email', ''))); cmd bq_commandes; n int := 0;
begin
  if length(p::text) > 12000 then raise exception 'Commande trop longue.'; end if;
  if mail !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then raise exception 'Adresse e-mail incorrecte.'; end if;
  if coalesce(trim(c->>'nom'), '') = '' then raise exception 'Indique ton nom.'; end if;
  perform bq_liberer();
  if (select count(*) from bq_commandes where lower(email) = mail and statut = 'attente') >= 3 then
    raise exception 'Tu as déjà 3 commandes en attente de paiement.'; end if;
  if (select count(*) from bq_commandes where statut = 'attente' and cree_le > now() - interval '1 hour') >= 40 then
    raise exception 'Trop de commandes en ce moment, réessaie plus tard.'; end if;
  select data into r from bq_reglages where id = 1;
  select x into v from jsonb_array_elements(r->'livraisons') x where x->>'id' = p->>'livraison';
  if v is null then raise exception 'Choisis un mode de livraison.'; end if;
  if (v->>'adresse')::boolean and (coalesce(trim(c->>'rue'), '') = '' or coalesce(trim(c->>'cp'), '') = '' or coalesce(trim(c->>'ville'), '') = '') then
    raise exception 'Adresse de livraison incomplète.'; end if;
  if not coalesce(r->'paiements' ? (p->>'paiement'), false) then raise exception 'Choisis un mode de paiement.'; end if;
  for l in select (x->>'id')::uuid id, sum((x->>'qte')::int)::int qte, min((x->>'qte')::int) mini from jsonb_array_elements(p->'lignes') x group by 1 order by 1 loop
    if l.mini < 1 then raise exception 'Quantité incorrecte.'; end if;
    select * into a from bq_produits where id = l.id and visible for update;
    if not found then raise exception 'Un article de ton panier n''est plus en vente.'; end if;
    if a.stock < l.qte then raise exception '% : il en reste %.', a.nom, a.stock; end if;
    update bq_produits set stock = stock - l.qte where id = a.id;
    articles := articles || jsonb_build_object('id', a.id, 'nom', a.nom, 'numero', a.numero, 'prix', a.prix, 'qte', l.qte);
    st := st + a.prix * l.qte; n := n + 1;
  end loop;
  if n = 0 then raise exception 'Ton panier est vide.'; end if;
  if coalesce(trim(p->>'code'), '') <> '' then
    pct := (bq_remise(p->>'code', st)->>'pourcent')::int;
    if pct is null then raise exception 'Ce code promo n''est pas valable.'; end if;
    rem := round(st * pct / 100.0);
  end if;
  fp := (v->>'prix')::int;
  if coalesce((v->>'offert_des')::int, 0) > 0 and st - rem >= (v->>'offert_des')::int then fp := 0; end if;
  insert into bq_commandes (numero, email, client, lignes, sous_total, remise, port, total, code, livraison, paiement)
  values ('C-' || nextval('bq_numero'), mail,
    jsonb_build_object('nom', c->>'nom', 'tel', c->>'tel', 'rue', c->>'rue', 'cp', c->>'cp', 'ville', c->>'ville', 'pays', c->>'pays', 'message', c->>'message'),
    articles, st, rem, fp, st - rem + fp, nullif(upper(trim(p->>'code')), ''), v->>'nom', p->>'paiement') returning * into cmd;
  perform bq_prevenir('Nouvelle commande ' || cmd.numero || ' : ' || to_char(cmd.total / 100.0, 'FM999990.00') || ' € (' || cmd.paiement || ')');
  return jsonb_build_object('numero', cmd.numero, 'jeton', cmd.jeton, 'email', cmd.email) || bq_vue(cmd);
end $$;

-- Ce que le client a le droit de voir de sa commande
create or replace function public.bq_vue(c public.bq_commandes) returns jsonb language sql stable security definer set search_path = public, pg_temp as $$
  select jsonb_build_object('numero', c.numero, 'lignes', c.lignes, 'sous_total', c.sous_total, 'remise', c.remise, 'port', c.port, 'total', c.total,
    'livraison', c.livraison, 'paiement', c.paiement, 'statut', c.statut, 'suivi', c.suivi, 'cree_le', c.cree_le, 'retractation_le', c.retractation_le,
    'payer', case when c.statut = 'attente' then (select jsonb_build_object('paypal', case when c.paiement = 'paypal' then data->>'paypal' end,
       'virement', case when c.paiement = 'virement' then data->>'virement' end) from bq_prive where id = 1) end) $$;

create or replace function public.bq_suivi(p_numero text, p_email text) returns jsonb language sql stable security definer set search_path = public, pg_temp as $$
  select bq_vue(c) from bq_commandes c where numero = upper(trim(p_numero)) and lower(email) = lower(trim(p_email)) $$;

create or replace function public.bq_retracter(p_numero text, p_email text) returns jsonb language plpgsql security definer set search_path = public, pg_temp as $$
declare c bq_commandes;
begin
  update bq_commandes set retractation_le = coalesce(retractation_le, now()) where numero = upper(trim(p_numero)) and lower(email) = lower(trim(p_email)) returning * into c;
  if not found then raise exception 'Commande introuvable.'; end if;
  perform bq_prevenir('Demande de rétractation sur la commande ' || c.numero);
  return bq_vue(c);
end $$;

create or replace function public.bq_statut(p_id uuid, p_statut text, p_suivi text, p_note text) returns void language plpgsql security definer set search_path = public, pg_temp as $$
declare c bq_commandes;
begin
  if not bq_est_gerant() then raise exception 'Réservé au gérant.'; end if;
  select * into c from bq_commandes where id = p_id for update;
  if not found then raise exception 'Commande introuvable.'; end if;
  if c.statut = 'annulee' and p_statut <> 'annulee' then raise exception 'Une commande annulée ne peut pas être rouverte.'; end if;
  if p_statut = 'annulee' and c.statut <> 'annulee' then
    update bq_produits p set stock = p.stock + (l->>'qte')::int from jsonb_array_elements(c.lignes) l where p.id = (l->>'id')::uuid;
  end if;
  update bq_commandes set statut = p_statut, suivi = coalesce(p_suivi, ''), note = coalesce(p_note, ''), maj_le = now() where id = p_id;
end $$;

-- Appelée par la fonction de paiement par carte, jamais par le navigateur
create or replace function public.bq_payee(p_id uuid, p_total int) returns void language plpgsql security definer set search_path = public, pg_temp as $$
declare c bq_commandes;
begin
  select * into c from bq_commandes where id = p_id for update;
  if not found or c.statut not in ('attente', 'annulee') then return; end if;
  if c.statut = 'annulee' then
    update bq_commandes set note = trim(note || ' ATTENTION : payée par carte après annulation, à rembourser ou à honorer.') where id = p_id and note not like '%ATTENTION%';
  elsif p_total <> c.total then
    update bq_commandes set note = trim(note || ' ATTENTION : montant payé différent du total.') where id = p_id;
  else
    update bq_commandes set statut = 'payee', maj_le = now() where id = p_id;
  end if;
  perform bq_prevenir('Paiement par carte reçu pour ' || c.numero);
end $$;

revoke all on function public.bq_liberer(), public.bq_prevenir(text), public.bq_vue(public.bq_commandes), public.bq_payee(uuid, int),
  public.bq_statut(uuid, text, text, text), public.bq_commander(jsonb), public.bq_suivi(text, text), public.bq_retracter(text, text), public.bq_remise(text, int)
  from public, anon, authenticated;
grant execute on function public.bq_payee(uuid, int) to service_role;
grant execute on function public.bq_statut(uuid, text, text, text) to authenticated;
grant execute on function public.bq_est_gerant(), public.bq_commander(jsonb), public.bq_suivi(text, text), public.bq_retracter(text, text), public.bq_remise(text, int) to anon, authenticated;

-- Photos des articles
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('bq-photos', 'bq-photos', true, 5242880, array['image/webp','image/jpeg','image/png']) on conflict (id) do nothing;
drop policy if exists bq_photos_ajout on storage.objects;
create policy bq_photos_ajout on storage.objects for insert to authenticated with check (bucket_id = 'bq-photos' and public.bq_est_gerant());
drop policy if exists bq_photos_retrait on storage.objects;
create policy bq_photos_retrait on storage.objects for delete to authenticated using (bucket_id = 'bq-photos' and public.bq_est_gerant());

insert into public.bq_prive (id) values (1) on conflict do nothing;
insert into public.bq_reglages (id, data) values (1, '{
  "nom": "L''Appel des Cartes", "annonce": "", "email": "", "paiements": [],
  "livraisons": [
    {"id":"lettre","nom":"Lettre suivie","detail":"Cartes à l''unité","prix":350,"offert_des":5000,"adresse":true},
    {"id":"colis","nom":"Colissimo","detail":"Boosters, displays et lots","prix":750,"offert_des":10000,"adresse":true}
  ], "legal": {}}') on conflict do nothing;

-- Notifications Discord (sans effet si le module n'est pas disponible)
do $$ begin create extension if not exists pg_net; exception when others then null; end $$;

-- >>> Ton compte gérant <<<
insert into public.bq_gerants select id from auth.users where lower(email) = lower('TON-ADRESSE-EMAIL') on conflict do nothing;
notify pgrst, 'reload schema';
select case when count(*) > 0 then 'Installation réussie' else 'ATTENTION : aucun compte trouvé avec cette adresse e-mail' end as resultat from public.bq_gerants;
