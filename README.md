# L'Appel des Cartes, boutique de cartes Dragon Ball

Site en ligne : https://appel-des-cartes.lappeldescartes.workers.dev

Site de vente : articles, recherche, panier, codes promo, commandes, suivi et espace de gestion.

| Dossier | Rôle |
|---|---|
| `site/` | Le site, tel qu'il est mis en ligne |
| `supabase/1-installation.sql` | La base de données, à coller une fois |
| `supabase/3-comptes-clients.sql` | Les comptes clients (séparés de ceux de l'appli), à coller après l'installation |
| `supabase/2-paiement-carte.ts` | Le paiement par carte (Stripe), facultatif |

## Mise en ligne

GitHub Pages interdit les sites de vente. Le code reste ici et Cloudflare (gratuit) l'affiche.

1. **Base** : Supabase > SQL Editor, coller `1-installation.sql`, remplacer l'adresse e-mail à la fin par celle du compte gérant, puis Run. Le résultat doit être « Installation réussie ».
2. **Site** : dash.cloudflare.com > Workers & Pages > Create > importer ce dépôt > Deploy, avec le nom `appel-des-cartes` (le même que dans `wrangler.jsonc`). Chaque changement sur GitHub met ensuite le site à jour.
3. **Réglages** : ouvrir le site, « Gestion » en bas de page, puis Réglages : informations légales, livraison, paiement.

Tant que l'étape 1 n'est pas faite, le site affiche des articles d'exemple.

## Paiement par carte

1. Supabase > Edge Functions : créer `bq-paiement`, coller `2-paiement-carte.ts`, désactiver « Verify JWT ».
2. Stripe > Développeurs > Webhooks : ajouter `https://<projet>.supabase.co/functions/v1/bq-paiement` avec les événements `checkout.session.completed` et `checkout.session.async_payment_succeeded`.
3. Supabase > Edge Functions > Secrets : `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `SITE_URL` (adresse du site). Ne jamais mettre ces clés sur GitHub.
4. Cocher « Carte bancaire » dans Réglages, après un achat d'essai avec les clés de test Stripe.

## Ancien jeu

Le jeu Atelier Filament est conservé dans la branche `jeu-atelier-filament`.
