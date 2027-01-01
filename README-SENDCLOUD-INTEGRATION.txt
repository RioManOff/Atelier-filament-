L'APPEL DES CARTES — INTÉGRATION SENDCLOUD (VERSION DE TRAVAIL)

CE QUI EST MODIFIÉ
- La fonction Supabase bq-sendcloud est remplacée par supabase/bq-sendcloud.ts.
- L'action gérant demande un shipping_option_code Sendcloud, crée la commande et demande une étiquette PDF synchronisée.
- Le PDF est téléchargé sur l'ordinateur après création.
- Le numéro de suivi, l'identifiant du colis et le code transporteur sont enregistrés dans bq_commandes.
- Une commande avec un parcel_id enregistré ne peut pas créer un deuxième colis par erreur.
- Migration additive : supabase/5-sendcloud.sql.
- Les deux copies de api.js sont mises à jour.

INSTALLATION
1. Dans Supabase > SQL Editor, exécuter supabase/5-sendcloud.sql.
2. Dans Supabase > Edge Functions > bq-sendcloud, remplacer le code par supabase/bq-sendcloud.ts.
3. Laisser Verify JWT désactivé seulement parce que la fonction vérifie elle-même bq_est_gerant pour toute action privée.
4. Vérifier les secrets existants : SENDCLOUD_PUBLIC_KEY, SENDCLOUD_SECRET_KEY, SUPABASE_URL et SUPABASE_SERVICE_ROLE_KEY (ou SUPABASE_SECRET_KEYS).
5. Déployer la fonction.
6. Dans Gestion, sur une commande payée, cliquer Envoyer à Sendcloud, saisir le code exact shipping_option_code correspondant au service actif, puis confirmer.

IMPORTANT
- L'adresse expéditeur Sendcloud configurée précédemment est référencée par l'ID 977042.
- La création/annonce d'une étiquette peut être facturée par Sendcloud. Ne pas tester sur une vraie commande sans vérifier le code et les tarifs.
- Le code transporteur doit être un code exact renvoyé par Sendcloud (API shipping-options); les exemples affichés dans les prompts ne sont pas des codes garantis.
- Le checkout du site n'est PAS encore converti en tarifs dynamiques Sendcloud et le sélecteur Mondial Relay n'est PAS encore intégré. Le checkout actuel continue d'utiliser les tarifs fixes configurés. Ne pas annoncer ces deux fonctions comme actives.
- L'étiquette est téléchargée au moment de la création; elle n'est pas archivée dans Supabase Storage. Le suivi et l'identifiant de colis sont conservés dans la base.
- Il faut faire un essai contrôlé avec une commande de test et confirmer le format réel de réponse de ton compte Sendcloud avant les expéditions clients.
