-- COMPTES CLIENTS DE LA BOUTIQUE : à passer après 1-installation.sql
-- Séparés des comptes de l'appli (auth.users) : table, mots de passe et sessions à part.
-- Mots de passe chiffrés (bcrypt), sessions gardées sous forme d'empreinte, blocage après 5 erreurs.
create table if not exists public.bq_clients (
  id uuid primary key default gen_random_uuid(), email text unique not null check (email = lower(email)), mdp text not null,
  cree_le timestamptz not null default now(), essais int not null default 0, bloque timestamptz, oubli_le timestamptz
);
create table if not exists public.bq_sessions (
  empreinte text primary key, client_id uuid not null references public.bq_clients(id) on delete cascade,
  genre text not null default 'session' check (genre in ('session', 'mdp')), expire timestamptz not null
);
create index if not exists bq_sessions_client on public.bq_sessions (client_id);
alter table public.bq_commandes add column if not exists client_id uuid references public.bq_clients(id) on delete set null;
alter table public.bq_commandes add column if not exists rattachee boolean not null default false;
create index if not exists bq_commandes_client on public.bq_commandes (client_id);
alter table public.bq_clients enable row level security;
alter table public.bq_sessions enable row level security;
revoke all on public.bq_clients, public.bq_sessions from anon, authenticated;

-- ---------- internes ----------
create or replace function public.bq_c_empreinte(t text) returns text language sql immutable set search_path = public, pg_temp as $$ select encode(sha256(convert_to(coalesce(t, ''), 'UTF8')), 'hex') $$;
create or replace function public.bq_c_id(p_session text) returns uuid language sql stable security definer set search_path = public, pg_temp as $$
  select client_id from bq_sessions where empreinte = bq_c_empreinte(p_session) and genre = 'session' and expire > now() $$;
create or replace function public.bq_c_ouvrir(p_client uuid, p_genre text, p_duree interval) returns text language plpgsql security definer set search_path = public, extensions, pg_temp as $$
declare t text := encode(gen_random_bytes(32), 'hex');
begin
  delete from bq_sessions where expire < now();
  insert into bq_sessions values (bq_c_empreinte(t), p_client, p_genre, now() + p_duree); return t;
end $$;
create or replace function public.bq_c_mdp_ok(p text) returns text language sql immutable set search_path = public, pg_temp as $$
  select case when length(coalesce(p, '')) < 8 then 'Choisis un mot de passe de 8 caractères minimum.' when octet_length(p) > 72 then 'Mot de passe trop long.' end $$;

-- ---------- pour le client ----------
-- Les erreurs sont renvoyées (et non levées) pour que le compteur d'essais soit bien enregistré.
create or replace function public.bq_client_inscrire(p_email text, p_mdp text) returns jsonb language plpgsql security definer set search_path = public, extensions, pg_temp as $$
declare m text := lower(trim(coalesce(p_email, ''))); i uuid;
begin
  if m !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' or length(m) > 150 then return jsonb_build_object('erreur', 'Adresse e-mail incorrecte.'); end if;
  if bq_c_mdp_ok(p_mdp) is not null then return jsonb_build_object('erreur', bq_c_mdp_ok(p_mdp)); end if;
  if (select count(*) from bq_clients where cree_le > now() - interval '1 hour') >= 60 then return jsonb_build_object('erreur', 'Trop de comptes créés en ce moment, réessaie plus tard.'); end if;
  insert into bq_clients (email, mdp) values (m, crypt(p_mdp, gen_salt('bf', 10))) on conflict (email) do nothing returning id into i;
  if i is null then return jsonb_build_object('erreur', 'Un compte existe déjà avec cette adresse : connecte-toi.'); end if;
  return jsonb_build_object('session', bq_c_ouvrir(i, 'session', interval '90 days'), 'email', m);
end $$;

create or replace function public.bq_c_verifier(p_id uuid, p_mdp text) returns text language plpgsql security definer set search_path = public, extensions, pg_temp as $$
declare c bq_clients;
begin
  select * into c from bq_clients where id = p_id for update;
  if c.id is null then perform crypt(coalesce(p_mdp, ''), gen_salt('bf', 10)); return 'E-mail ou mot de passe incorrect.'; end if;
  if c.bloque > now() then return 'Trop d''essais : réessaie dans 15 minutes.'; end if;
  if c.mdp = crypt(coalesce(p_mdp, ''), c.mdp) then update bq_clients set essais = 0, bloque = null where id = c.id; return null; end if;
  update bq_clients set essais = case when c.essais >= 4 then 0 else c.essais + 1 end, bloque = case when c.essais >= 4 then now() + interval '15 minutes' end where id = c.id;
  return 'E-mail ou mot de passe incorrect.';
end $$;

create or replace function public.bq_client_connecter(p_email text, p_mdp text) returns jsonb language plpgsql security definer set search_path = public, pg_temp as $$
declare i uuid; e text; m text := lower(trim(coalesce(p_email, '')));
begin
  select id into i from bq_clients where email = m;
  e := bq_c_verifier(i, p_mdp); if e is not null then return jsonb_build_object('erreur', e); end if;
  return jsonb_build_object('session', bq_c_ouvrir(i, 'session', interval '90 days'), 'email', m);
end $$;

create or replace function public.bq_client_sortir(p_session text) returns void language sql security definer set search_path = public, pg_temp as $$
  delete from bq_sessions where empreinte = bq_c_empreinte(p_session) $$;

create or replace function public.bq_client_commandes(p_session text) returns jsonb language plpgsql stable security definer set search_path = public, pg_temp as $$
declare i uuid := bq_c_id(p_session);
begin
  if i is null then return jsonb_build_object('expire', true); end if;
  return jsonb_build_object(
    'commandes', coalesce((select jsonb_agg(bq_vue(c) || jsonb_build_object('email', c.email) || case when c.rattachee then '{}'::jsonb else jsonb_build_object('jeton', c.jeton) end order by c.cree_le desc) from bq_commandes c where c.client_id = i), '[]'::jsonb),
    -- dernière adresse, seulement d'une commande passée en étant connecté
    'client', (select c.client from bq_commandes c where c.client_id = i and not c.rattachee order by c.cree_le desc limit 1));
end $$;

create or replace function public.bq_client_commander(p jsonb, p_session text) returns jsonb language plpgsql security definer set search_path = public, pg_temp as $$
declare r jsonb := bq_commander(p);
begin
  update bq_commandes set client_id = bq_c_id(p_session) where numero = r->>'numero'; return r;
end $$;

create or replace function public.bq_client_rattacher(p_session text, p_numero text, p_email text) returns jsonb language plpgsql security definer set search_path = public, pg_temp as $$
declare i uuid := bq_c_id(p_session);
begin
  if i is null then return jsonb_build_object('erreur', 'Connecte-toi d''abord.'); end if;
  update bq_commandes set client_id = i, rattachee = true where numero = upper(trim(p_numero)) and lower(email) = lower(trim(p_email)) and client_id is null;
  if not found and not exists (select 1 from bq_commandes where numero = upper(trim(p_numero)) and client_id = i) then
    return jsonb_build_object('erreur', 'Aucune commande libre avec ce numéro et cette adresse.'); end if;
  return '{}'::jsonb;
end $$;

create or replace function public.bq_client_changer_mdp(p_session text, p_ancien text, p_nouveau text) returns jsonb language plpgsql security definer set search_path = public, extensions, pg_temp as $$
declare i uuid := bq_c_id(p_session); e text;
begin
  if i is null then return jsonb_build_object('erreur', 'Connecte-toi d''abord.'); end if;
  if bq_c_mdp_ok(p_nouveau) is not null then return jsonb_build_object('erreur', bq_c_mdp_ok(p_nouveau)); end if;
  e := bq_c_verifier(i, p_ancien); if e is not null then return jsonb_build_object('erreur', replace(e, 'E-mail ou mot', 'Ancien mot')); end if;
  update bq_clients set mdp = crypt(p_nouveau, gen_salt('bf', 10)), oubli_le = null where id = i;
  delete from bq_sessions where client_id = i and empreinte <> bq_c_empreinte(p_session);
  return '{}'::jsonb;
end $$;

create or replace function public.bq_client_supprimer(p_session text, p_mdp text) returns jsonb language plpgsql security definer set search_path = public, pg_temp as $$
declare i uuid := bq_c_id(p_session); e text;
begin
  if i is null then return jsonb_build_object('erreur', 'Connecte-toi d''abord.'); end if;
  e := bq_c_verifier(i, p_mdp); if e is not null then return jsonb_build_object('erreur', replace(e, 'E-mail ou mot', 'Mot')); end if;
  delete from bq_clients where id = i; return '{}'::jsonb;
end $$;

-- Mot de passe oublié : la réponse est la même que le compte existe ou non ; le gérant envoie ensuite le lien
create or replace function public.bq_client_oubli(p_email text) returns void language plpgsql security definer set search_path = public, pg_temp as $$
begin
  update bq_clients set oubli_le = now() where email = lower(trim(p_email)) and (oubli_le is null or oubli_le < now() - interval '1 hour');
  if found then perform bq_prevenir('Un client a oublié son mot de passe : envoie-lui un lien depuis Gestion, onglet Clients.'); end if;
end $$;

create or replace function public.bq_client_nouveau_mdp(p_jeton text, p_nouveau text) returns jsonb language plpgsql security definer set search_path = public, extensions, pg_temp as $$
declare i uuid;
begin
  if bq_c_mdp_ok(p_nouveau) is not null then return jsonb_build_object('erreur', bq_c_mdp_ok(p_nouveau)); end if;
  delete from bq_sessions where empreinte = bq_c_empreinte(p_jeton) and genre = 'mdp' and expire > now() returning client_id into i;
  if i is null then return jsonb_build_object('erreur', 'Ce lien a expiré ou a déjà servi. Demande un nouveau lien.'); end if;
  update bq_clients set mdp = crypt(p_nouveau, gen_salt('bf', 10)), oubli_le = null, essais = 0, bloque = null where id = i;
  delete from bq_sessions where client_id = i;
  return jsonb_build_object('session', bq_c_ouvrir(i, 'session', interval '90 days'), 'email', (select email from bq_clients where id = i));
end $$;

-- ---------- pour le gérant ----------
create or replace function public.bq_clients_liste() returns jsonb language plpgsql stable security definer set search_path = public, pg_temp as $$
begin
  if not bq_est_gerant() then raise exception 'Réservé au gérant.'; end if;
  return coalesce((select jsonb_agg(jsonb_build_object('id', c.id, 'email', c.email, 'cree_le', c.cree_le, 'oubli_le', c.oubli_le,
    'commandes', (select count(*) from bq_commandes o where o.client_id = c.id)) order by c.oubli_le desc nulls last, c.cree_le desc) from bq_clients c), '[]'::jsonb);
end $$;
create or replace function public.bq_clients_lien(p_id uuid) returns text language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if not bq_est_gerant() then raise exception 'Réservé au gérant.'; end if;
  delete from bq_sessions where client_id = p_id and genre = 'mdp';
  update bq_clients set oubli_le = null where id = p_id;
  return bq_c_ouvrir(p_id, 'mdp', interval '24 hours');
end $$;

revoke all on function public.bq_c_empreinte(text), public.bq_c_id(text), public.bq_c_ouvrir(uuid, text, interval), public.bq_c_mdp_ok(text), public.bq_c_verifier(uuid, text),
  public.bq_client_inscrire(text, text), public.bq_client_connecter(text, text), public.bq_client_sortir(text), public.bq_client_commandes(text), public.bq_client_commander(jsonb, text),
  public.bq_client_rattacher(text, text, text), public.bq_client_changer_mdp(text, text, text), public.bq_client_supprimer(text, text), public.bq_client_oubli(text), public.bq_client_nouveau_mdp(text, text),
  public.bq_clients_liste(), public.bq_clients_lien(uuid) from public, anon, authenticated;
grant execute on function public.bq_client_inscrire(text, text), public.bq_client_connecter(text, text), public.bq_client_sortir(text), public.bq_client_commandes(text), public.bq_client_commander(jsonb, text),
  public.bq_client_rattacher(text, text, text), public.bq_client_changer_mdp(text, text, text), public.bq_client_supprimer(text, text), public.bq_client_oubli(text), public.bq_client_nouveau_mdp(text, text) to anon, authenticated;
grant execute on function public.bq_clients_liste(), public.bq_clients_lien(uuid) to authenticated;
notify pgrst, 'reload schema';
