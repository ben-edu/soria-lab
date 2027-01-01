# K06 · Scaling, auto-réparation, mise à jour et rollback

À partir de [K05](../configuration/README.md), conserve les deux Deployments (une réplique chacun), les deux Services, la ConfigMap en B, le Pod Catalogue en A et le Secret de démonstration monté dans Commandes. Ferme l’ancien port-forward. Vérifie le contexte avant toute mutation. Le scénario utilise exclusivement les images CloudShop et les ressources existantes.

## 1. Scaling et configuration

```bash
kubectl config current-context
kubectl get deployments,services -n cloudshop
kubectl get pods -n cloudshop -l app=catalogue
kubectl exec deploy/catalogue -n cloudshop -- printenv SHOP_MESSAGE
```

Contexte attendu : k3d-cloudshop-k8s. Note le nom du Pod initial et son message A. Si l’état diffère, reprendre la fin du TP K05 sans réappliquer le manifeste initial.

```bash
kubectl scale deployment/catalogue --replicas=3 -n cloudshop
kubectl rollout status deployment/catalogue -n cloudshop
kubectl get pods -n cloudshop -l app=catalogue
kubectl exec NOM_DU_POD -n cloudshop -- printenv SHOP_MESSAGE
kubectl get endpointslices -n cloudshop
```

Remplacer NOM_DU_POD par chacun des trois noms. Le Pod initial affiche A et les deux nouveaux B. Le Service Catalogue dispose de trois endpoints prêts après convergence. Le scaling ne change pas le modèle de Pod.

## 2. Auto-réparation

```bash
kubectl delete pod NOM_DU_POD_INITIAL -n cloudshop
kubectl get pods -n cloudshop -l app=catalogue
kubectl exec NOM_DU_NOUVEAU_POD -n cloudshop -- printenv SHOP_MESSAGE
```

Supprimer uniquement le Pod Catalogue initial (A). Attendre trois Pods Ready 1/1, relever le nouveau nom, vérifier B. Les deux autres Pods restent présents. Le ReplicaSet remplace le Pod disparu pour maintenir trois répliques ; le Service reste en place.

## 3. Préparer l’image Commandes 1.1

```bash
kubectl scale deployment/commandes --replicas=2 -n cloudshop
kubectl rollout status deployment/commandes -n cloudshop
cd ~/cloudshop-lab/labs/cloudshop
docker image ls cloudshop-commandes
```

Si l’image 1.1 du lab est absente, construire à partir du Dockerfile original, sans écraser 1.0 :

```bash
docker build -f Dockerfile.commandes --build-arg APP_VERSION=1.1 -t cloudshop-commandes:1.1 .
```

Puis importer :

```bash
k3d image import cloudshop-commandes:1.1 -c cloudshop-k8s
```

Dans un autre terminal :

```bash
kubectl port-forward svc/catalogue 18083:8080 -n cloudshop
```

Ouvrir http://127.0.0.1:18083/ et commander deux claviers (50 €, Commandes 1.0). Le tunnel ne prouve pas une répartition de charge entre tous les Pods Catalogue. On peut aussi lire la réponse JSON du même contrat :

```bash
curl -H 'Content-Type: application/json' -d '{"product_id":"P01","quantity":2}' http://127.0.0.1:18083/api/orders
```

## 4. Rolling update, puis rollback

Option : dans un troisième terminal, suivre les Pods Commandes pendant l'opération avec `kubectl get pods -n cloudshop -l app=commandes -w`. Arrêter le suivi avec Ctrl+C.

```bash
kubectl set image deployment/commandes commandes=cloudshop-commandes:1.1 -n cloudshop
kubectl rollout status deployment/commandes -n cloudshop
kubectl get replicasets -n cloudshop
```

Refaire la commande simulée (50 €, version 1.1 et remerciement). Les sondes et la stratégie progressive maintiennent les instances prêtes dans les conditions attendues ; cela ne constitue pas un test de continuité absolue.

```bash
kubectl rollout history deployment/commandes -n cloudshop
kubectl rollout undo deployment/commandes -n cloudshop
kubectl rollout status deployment/commandes -n cloudshop
kubectl get deployments,services -n cloudshop
```

Refaire la commande : 50 €, version 1.0, texte initial. Le rollback concerne le modèle de Pod, pas les autres objets (ConfigMap, Secret) ni le nombre souhaité de répliques. Il ne faut pas réappliquer les anciens YAML.

## État conservé pour K07

Catalogue 3/3, message B ; Commandes 2/2, image 1.0, Secret monté en lecture seule ; les deux Services inchangés. Conserver les images 1.0 et 1.1. Fermer uniquement le port-forward. Aucun autre objet de test à supprimer. Les changements effectués par kubectl scale et set image sont dans les objets du cluster, pas dans les manifests locaux.
