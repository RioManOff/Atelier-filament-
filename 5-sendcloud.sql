-- Migration Sendcloud additive. À exécuter une seule fois dans Supabase > SQL Editor.
-- N'efface aucune donnée et ne touche pas aux moyens de paiement.
alter table public.bq_commandes
  add column if not exists sendcloud_parcel_id text,
  add column if not exists sendcloud_tracking_url text,
  add column if not exists sendcloud_shipping_option_code text,
  add column if not exists sendcloud_label_created_at timestamptz,
  add column if not exists colis_poids_kg numeric(8,3),
  add column if not exists colis_longueur_cm numeric(8,2),
  add column if not exists colis_largeur_cm numeric(8,2),
  add column if not exists colis_hauteur_cm numeric(8,2);
create unique index if not exists bq_commandes_sendcloud_parcel_unique
  on public.bq_commandes(sendcloud_parcel_id) where sendcloud_parcel_id is not null;
notify pgrst, 'reload schema';
select 'Migration Sendcloud installée.' as resultat;
