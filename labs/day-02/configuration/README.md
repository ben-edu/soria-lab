# K05 · ConfigMap et Secret — CloudShop

Suite de K04. Conserver un Deployment catalogue et un Deployment commandes disponibles, ainsi que le Service commandes, dans le namespace cloudshop. Les images 1.0 sont déjà présentes. Aucun véritable mot de passe dans ces fichiers.

```bash
cd ~/cloudshop-lab/labs/day-02/configuration
kubectl config current-context
kubectl get deployments,services -n cloudshop
kubectl apply -f catalogue-service.yaml
```

Le contexte doit être k3d-cloudshop-k8s. Dans un second terminal :

```bash
kubectl port-forward svc/catalogue 18083:8080 -n cloudshop
```

Ouvrir http://127.0.0.1:18083/ sur le poste, ou lire `/info` avec curl. Message initial : Bienvenue dans CloudShop.

Créer la ConfigMap. Fermer le tunnel (Ctrl+C) avant de modifier le Deployment, puis le rouvrir avec la même commande lorsque le remplacement est terminé.

```bash
kubectl apply -f cloudshop-config.yaml
kubectl apply -f catalogue-configured.yaml
kubectl rollout status deployment/catalogue -n cloudshop
```

Catalogue affiche « Bienvenue chez CloudShop » avec la même image 1.0. Modifier ensuite uniquement la clé SHOP_MESSAGE dans le fichier de départ.

```bash
nano cloudshop-config.yaml
```

Remplacer sa valeur par `CloudShop - Nouvelle collection` ; enregistrer.

```bash
kubectl apply -f cloudshop-config.yaml
kubectl get configmap cloudshop-config -n cloudshop -o yaml
```

Actualiser la boutique. L'objet ConfigMap contient B tandis que le Pod existant conserve A dans son environnement, tant qu'il n'a pas été recréé. Conserver cette situation pour K06 ; si le Pod a été recréé entre-temps, changer à nouveau seulement la valeur de la ConfigMap.

Préparer le futur mot de passe de base de données de Commandes avec un Secret fictif. La base n'existe pas encore. Le Deployment de Commandes monte le Secret en lecture seule : vérifier seulement la présence du fichier.

```bash
kubectl apply -f cloudshop-secret-demo.yaml
kubectl apply -f commandes-with-secret.yaml
kubectl rollout status deployment/commandes -n cloudshop
kubectl exec deploy/commandes -n cloudshop -- ls /run/cloudshop-secrets
```

Attendu : DB_PASSWORD. Ne pas afficher ni utiliser un véritable secret. Fermer le tunnel Catalogue. Garder les deux Deployments (une réplique chacun), les deux Services, la ConfigMap modifiée et le Secret de démonstration. Ne pas réappliquer le manifeste initial de K03 : il écraserait ces nouvelles configurations.
