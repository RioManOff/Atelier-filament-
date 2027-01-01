-- Marché entre membres. À coller après 3-comptes-clients.sql.
create table if not exists public.bq_annonces (
  id uuid primary key default gen_random_uuid(), vendeur uuid not null references public.bq_clients(id) on delete cascade,
  pseudo text not null check (length(pseudo) between 2 and 30), titre text not null check (length(titre) between 3 and 80),
  prix int not null check (prix between 50 and 1000000), etat text not null check (etat in ('Neuf','Near Mint','Bon','Usé')),
  description text not null default '' check (length(description) <= 1000),
  photo text not null check (photo ~ '^data:image/jpeg;base64,[A-Za-z0-9+/=]+$' and length(photo) <= 250000),
  vendue boolean not null default false, signalements uuid[] not null default '{}', cree_le timestamptz not null default now()
);
create table if not exists public.bq_messages (
  id bigint generated always as identity primary key, annonce uuid not null references public.bq_annonces(id) on delete cascade,
  acheteur uuid not null references public.bq_clients(id) on delete cascade, auteur uuid not null references public.bq_clients(id) on delete cascade,
  texte text not null check (length(texte) between 1 and 500), cree_le timestamptz not null default now()
);
alter table public.bq_annonces add column if not exists verso text check (verso ~ '^data:image/jpeg;base64,[A-Za-z0-9+/=]+$' and length(verso) <= 250000);
alter table public.bq_annonces enable row level security;
alter table public.bq_messages enable row level security;
revoke all on public.bq_annonces, public.bq_messages from anon, authenticated;

create or replace function public.bq_marche(p_action text, p_session text default null, p jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare moi uuid := bq_c_id(p_session); a bq_annonces; ach uuid;
begin
  if p_action = 'liste' then
    return coalesce((select jsonb_agg(x) from (select id, pseudo, titre, prix, etat, description, photo, verso, vendue, vendeur = moi as a_moi
      from bq_annonces where cardinality(signalements) < 3 and (not vendue or vendeur = moi) order by cree_le desc limit 40) x), '[]');
  end if;
  if moi is null then return '{"erreur":"Connecte-toi dans Compte pour continuer."}'; end if;
  if p_action = 'publier' then
    if p->>'verso' is null or p->>'verso' = '' then return '{"erreur":"Ajoute la photo du verso."}'; end if;
    if (select count(*) from bq_annonces where vendeur = moi and cree_le > now() - interval '1 day') >= 10 then return '{"erreur":"10 annonces par jour au maximum."}'; end if;
    insert into bq_annonces (vendeur, pseudo, titre, prix, etat, description, photo, verso)
      values (moi, trim(p->>'pseudo'), trim(p->>'titre'), (p->>'prix')::int, p->>'etat', coalesce(p->>'description', ''), p->>'photo', p->>'verso');
    return '{}';
  end if;
  if p_action = 'messages' then
    return coalesce((select jsonb_agg(x order by x.id) from (select m.id, m.annonce, m.acheteur, m.texte, n.titre, m.auteur = moi as a_moi, n.vendeur = moi as je_vends
      from bq_messages m join bq_annonces n on n.id = m.annonce where moi in (m.acheteur, n.vendeur) order by m.id desc limit 200) x), '[]');
  end if;
  select * into a from bq_annonces where id = (p->>'id')::uuid;
  if a.id is null then return '{"erreur":"Cette annonce n''existe plus."}'; end if;
  if p_action = 'message' then
    ach := case when a.vendeur = moi then (p->>'acheteur')::uuid else moi end;
    if ach is null or (a.vendeur = moi and not exists (select 1 from bq_messages where annonce = a.id and acheteur = ach)) then return '{"erreur":"Conversation introuvable."}'; end if;
    if (select count(*) from bq_messages where auteur = moi and cree_le > now() - interval '1 hour') >= 30 then return '{"erreur":"Trop de messages, réessaie plus tard."}'; end if;
    insert into bq_messages (annonce, acheteur, auteur, texte) values (a.id, ach, moi, trim(p->>'texte'));
  elsif p_action = 'signaler' then
    update bq_annonces set signalements = array_append(signalements, moi) where id = a.id and not moi = any(signalements);
  elsif a.vendeur <> moi then return '{"erreur":"Ce n''est pas ton annonce."}';
  elsif p_action = 'vendue' then update bq_annonces set vendue = true where id = a.id;
  elsif p_action = 'supprimer' then delete from bq_annonces where id = a.id;
  end if;
  return '{}';
end $$;
grant execute on function public.bq_marche(text, text, jsonb) to anon, authenticated;
