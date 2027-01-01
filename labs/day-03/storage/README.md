# Kubernetes 7 — Stockage et persistance

Reprendre la fin de K06 : namespace cloudshop, Catalogue 3/3, Commandes 2/2 (1.0), Services catalogue et commandes, ConfigMap en B, Secret cloudshop-db-secret. Ne pas réinitialiser le cluster.

Ce TP complète la boutique : les commandes de démonstration deviennent des lignes SQL à partir de la version 1.2. Les commandes simulées des versions précédentes n'étaient pas archivées. Le Secret fictif de K05 sert uniquement au lab ; ne pas utiliser de données réelles.

Depuis la racine du dépôt, récupérer les nouveaux fichiers si nécessaire sans écraser ses modifications locales. Depuis labs/day-03/storage :

```bash
kubectl config current-context
kubectl get storageclass
kubectl apply -f postgres.yaml
kubectl rollout status statefulset/postgres -n cloudshop
kubectl get pods,pvc -n cloudshop
kubectl get pv
kubectl exec -i postgres-0 -n cloudshop -- psql -U cloudshop -d cloudshop < schema.sql
```

Le runtime du Node récupère directement l’image publique PostgreSQL si elle est absente dans son cache. Le cluster doit pouvoir accéder au registre ; il n’est pas nécessaire de passer par Docker et k3d image import.

Depuis labs/cloudshop :

```bash
docker build -f Dockerfile.commandes.persistence -t cloudshop-commandes:1.2 .
k3d image import cloudshop-commandes:1.2 -c cloudshop-k8s
```

Depuis labs/day-03/storage :

```bash
kubectl apply -f commandes-persistence.yaml
kubectl rollout status deployment/commandes -n cloudshop
kubectl port-forward svc/catalogue 18083:8080 -n cloudshop
```

Dans le navigateur local, http://127.0.0.1:18083, commander deux claviers (50 €) ; la réponse doit confirmer l'enregistrement. Dans un autre terminal :

```bash
kubectl exec postgres-0 -n cloudshop -- psql -U cloudshop -d cloudshop -c "SELECT * FROM commandes;"
kubectl exec postgres-0 -n cloudshop -- sh -c 'echo TEMPORAIRE > /temporaire/probe.txt'
kubectl exec postgres-0 -n cloudshop -- cat /temporaire/probe.txt
kubectl delete pod postgres-0 -n cloudshop
kubectl get pods -n cloudshop
```

Attendre postgres-0 Ready 1/1, puis vérifier :

```bash
kubectl exec postgres-0 -n cloudshop -- ls /temporaire
kubectl exec postgres-0 -n cloudshop -- psql -U cloudshop -d cloudshop -c "SELECT * FROM commandes;"
kubectl get pvc -n cloudshop
kubectl get pv
```

Le fichier temporaire disparaît ; les lignes SQL et le PVC restent. Le StatefulSet réutilise le même nom et la même demande de stockage. Le stockage local-path dépend du Node et de son disque. Une réplique PostgreSQL n'est pas hautement disponible ; plusieurs PVC distincts ne constituent pas une réplication. Ne pas supprimer le PVC ni le cluster : le TP suivant utilise la boutique et sa base. Fermer le tunnel (Ctrl+C).
