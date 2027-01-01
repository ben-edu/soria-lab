# Kubernetes 8 — Exploitation et diagnostic

Reprendre la fin de K07 sur le cluster dédié au lab : Catalogue 3/3 (1.0, message B), Commandes 2/2 (1.2), postgres-0 Ready, trois Services, ConfigMap, Secret et PVC Bound. Aucune réinstallation et aucune suppression. Ces commandes ne sont pas destinées à un cluster de production.

## 1. Observer et reproduire

```bash
kubectl config current-context
kubectl get nodes
kubectl get pods,services,pvc -n cloudshop
kubectl port-forward svc/catalogue 18083:8080 -n cloudshop
```

Dans un autre terminal, effectuer une commande fictive, 50 € attendu, HTTP 200 :

```bash
curl -i --json '{"product_id":"P01","quantity":2}' http://127.0.0.1:18083/api/orders
```

## 2. Incident contrôlé et correction

Modifier uniquement l'adresse de la base utilisée par Commandes. Cela provoque temporairement l'échec des commandes ; Catalogue, les Pods et la base restent disponibles. Ne pas poursuivre tant que l'état initial n'est pas correct.

```bash
kubectl set env deployment/commandes DB_HOST=postgres-inexistant -n cloudshop
kubectl rollout status deployment/commandes -n cloudshop
curl -i --json '{"product_id":"P01","quantity":2}' http://127.0.0.1:18083/api/orders
kubectl get pods -n cloudshop
kubectl logs -l app=catalogue --tail=10 -n cloudshop
kubectl logs -l app=commandes --tail=10 -n cloudshop
kubectl describe pod NOM_DU_POD_COMMANDES -n cloudshop
kubectl get events -n cloudshop
kubectl exec deploy/commandes -n cloudshop -- printenv DB_HOST
kubectl get services,endpointslices -n cloudshop
```

Remplacer NOM_DU_POD_COMMANDES par un nom Ready réellement affiché. HTTP 503 attendu, bien que les processus soient prêts. DB_HOST ne correspond à aucun Service. Les logs montrent le statut HTTP mais pas forcément la cause exacte. Restaurer la seule valeur modifiée (si interrompu, effectuer la correction dès que possible) :

```bash
kubectl set env deployment/commandes DB_HOST=postgres -n cloudshop
kubectl rollout status deployment/commandes -n cloudshop
curl -i --json '{"product_id":"P01","quantity":2}' http://127.0.0.1:18083/api/orders
```

HTTP 200, total 5000 centimes, version 1.2, nouvel identifiant. Les commandes antérieures restent dans PostgreSQL. Fermer uniquement le port-forward (Ctrl+C) avant de modifier Catalogue.

## 3. Introduire les demandes et limites

Valeurs pédagogiques, non dimensionnement de production. Les demandes servent au placement ; les limites CPU conduisent à la limitation du temps CPU, les limites mémoire peuvent entraîner un OOMKill.

```bash
kubectl set resources deployment/catalogue --requests=cpu=100m,memory=64Mi --limits=cpu=500m,memory=128Mi -n cloudshop
kubectl rollout status deployment/catalogue -n cloudshop
kubectl set resources deployment/commandes --requests=cpu=100m,memory=128Mi --limits=cpu=500m,memory=256Mi -n cloudshop
kubectl rollout status deployment/commandes -n cloudshop
kubectl get pods -n cloudshop
kubectl describe pod NOM_DU_POD_CATALOGUE -n cloudshop
```

Le Pod Catalogue est Burstable : requests/limits différentes. Ne pas modifier le StatefulSet PostgreSQL. Rouvrir le tunnel vers Catalogue, effectuer une nouvelle commande et fermer le tunnel.

Conserver Catalogue 3/3 et Commandes 2/2 avec requests/limits, PostgreSQL 1/1, les trois Services, ConfigMap, Secret, PVC et les données enregistrées. Les mesures d'utilisation et le HPA sont l'objet de K09.
