# CloudShop — premier déploiement Kubernetes

Prérequis : images CloudShop 1.0 du [TP Docker](../../../README.md), cluster de [la leçon précédente](../cluster/README.md), contexte `k3d-cloudshop-k8s` et trois Nodes Ready. Répertoire local `~/cloudshop-lab`. Ne pas continuer si le contexte ou la destination API ne correspondent pas au laboratoire.

```bash
cd ~/cloudshop-lab/labs/day-01/kubernetes
kubectl config current-context
kubectl config view --minify
kubectl get nodes
docker image ls
k3d image import cloudshop-catalogue:1.0 cloudshop-commandes:1.0 -c cloudshop-k8s
kubectl get namespaces
```

Créer le namespace seulement s'il n'existe pas. Si déjà utilisé, inspecter ses ressources ; ne pas appliquer à un namespace inconnu ou contenant d'autres ressources.

```bash
kubectl create namespace cloudshop
kubectl get pods -n cloudshop
cat cloudshop-initial.yaml
kubectl apply -f cloudshop-initial.yaml
kubectl get deployments -n cloudshop
kubectl get pods -n cloudshop -o wide
kubectl get replicasets -n cloudshop
kubectl get services -n cloudshop
```

Manifeste original du scénario : deux Deployments, un Pod chacun, un Service ClusterIP interne commandes. L'import local permet `imagePullPolicy: Never`. Attendre Ready (1/1 pour les deux Pods) avant le test. Aucune exposition du Catalogue sur l'hôte à ce stade.

```bash
kubectl exec -i -n cloudshop deploy/catalogue -- python - < check-order.py
kubectl logs -n cloudshop deploy/catalogue
kubectl logs -n cloudshop deploy/commandes
kubectl exec -n cloudshop deploy/catalogue -- hostname
```

Le test lisible est en Python standard, déjà présent dans l'image ; il ne crée ni ne modifie de ressource Kubernetes. Il effectue une commande métier simulée, non persistée : 200, 5000 centimes, version 1.0 et instance Commandes attendus. Les IP et noms d'instances varient. Conserver les ressources pour la prochaine leçon ; pas de nettoyage global.
