-- COMPTES CLIENTS : à passer après 1-installation.sql
-- Une commande est reliée au compte connecté au moment de l'achat (jamais à l'e-mail seul, qui n'est pas vérifié).
alter table public.bq_commandes add column if not exists user_id uuid default auth.uid() references auth.users(id) on delete set null;
alter table public.bq_commandes add column if not exists rattachee boolean not null default false;
create index if not exists bq_commandes_user on public.bq_commandes (user_id);

create or replace function public.bq_mes_commandes() returns jsonb language sql stable security definer set search_path = public, pg_temp as $$
  select jsonb_build_object(
    'commandes', coalesce((select jsonb_agg(bq_vue(c) || jsonb_build_object('email', c.email) || case when c.rattachee then '{}'::jsonb else jsonb_build_object('jeton', c.jeton) end order by c.cree_le desc)
      from bq_commandes c where auth.uid() is not null and c.user_id = auth.uid()), '[]'::jsonb),
    -- dernière adresse, seulement d'une commande passée en étant connecté
    'client', (select c.client from bq_commandes c where auth.uid() is not null and c.user_id = auth.uid() and not c.rattachee order by c.cree_le desc limit 1)) $$;

create or replace function public.bq_rattacher(p_numero text, p_email text) returns void language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if auth.uid() is null then raise exception 'Connecte-toi d''abord.'; end if;
  update bq_commandes set user_id = auth.uid(), rattachee = true where numero = upper(trim(p_numero)) and lower(email) = lower(trim(p_email)) and user_id is null;
  if not found and not exists (select 1 from bq_commandes where numero = upper(trim(p_numero)) and user_id = auth.uid()) then
    raise exception 'Aucune commande libre avec ce numéro et cette adresse.'; end if;
end $$;

revoke all on function public.bq_mes_commandes(), public.bq_rattacher(text, text) from public, anon, authenticated;
grant execute on function public.bq_mes_commandes(), public.bq_rattacher(text, text) to authenticated;
notify pgrst, 'reload schema';
