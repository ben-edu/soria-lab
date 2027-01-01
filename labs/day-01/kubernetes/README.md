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

## K04 · Comparer les architectures, puis les Pods

Depuis ce dossier, conserve le namespace et les deux Deployments de K03. L’image monolithique a été construite en K01. Importe-la puis utilise le même mode de déploiement que pour les microservices.

```bash
k3d image import cloudshop-monolith:1.0 -c cloudshop-k8s
kubectl apply -f monolith-deployment.yaml
kubectl get deployments -n cloudshop
```

Dans `cloudshop-initial.yaml`, Catalogue utilise `ORDERS_URL=http://commandes:8080`. Dans le Deployment `monolith`, la même instance assure les deux fonctions. Attends que les trois Deployments affichent 1/1.

Pour isoler l’effet du contrôleur, utilise l’image **Commandes** des deux côtés. Le témoin porte `run=temoin`. Les Pods gérés portent `app=commandes`.

```bash
kubectl run temoin --image=cloudshop-commandes:1.0 --image-pull-policy=Never -n cloudshop
kubectl get pods -n cloudshop -o wide
```

Note le nom et l’IP du Pod prêt dont le nom commence par `commandes-`. Remplace `NOM_DU_POD_COMMANDES` par ce nom exact.

```bash
kubectl delete pod temoin -n cloudshop
kubectl delete pod NOM_DU_POD_COMMANDES -n cloudshop
kubectl get pods -n cloudshop -o wide
```

Le témoin reste absent. Repère le nouveau Pod Commandes en 1/1 et compare son nom et son IP à ton relevé. Une IP peut être réutilisée. Le Service `commandes` de K03 garde son adresse. Dans un premier terminal, ouvre Catalogue sur le poste.

```bash
kubectl port-forward -n cloudshop deployment/catalogue 18082:8080
```

Dans un second terminal, passe une commande. Les deux claviers valent 5 000 centimes. Le champ `order_instance` doit correspondre au nouveau Pod Commandes. Ferme le tunnel avec Ctrl+C dans le premier terminal.

```bash
curl --json '{"product_id":"P01","quantity":2}' http://127.0.0.1:18082/api/orders
```

Crée maintenant le Service du témoin à partir du YAML fourni. Recrée le Pod indépendant, puis observe le Service avant de choisir sa cible.

```bash
kubectl apply -f service-temoin.yaml
kubectl run temoin --image=cloudshop-commandes:1.0 --image-pull-policy=Never -n cloudshop
kubectl describe service temoin -n cloudshop
```

Le Service possède une ClusterIP, mais aucune destination. Comment le relier au Pod ? Ajoute un label, puis complète le même manifeste Service.

```bash
kubectl label pod temoin app=temoin -n cloudshop
nano service-temoin.yaml
```

Sous `type: ClusterIP` dans `spec`, ajoute ces deux lignes avec leur indentation.

```yaml
  selector:
    app: temoin
```

Enregistre puis applique le fichier. Le Service conserve sa ClusterIP.

```bash
kubectl apply -f service-temoin.yaml
kubectl get endpointslices -n cloudshop
```

Pour recommencer l'expérience, reprends la version initiale de `service-temoin.yaml` du dépôt, sans sélecteur.

Sur la ligne `temoin-…`, retrouve l’adresse du Pod prêt et son port 8080. Le Service reçoit les requêtes sur le port 80. Termine en retirant seulement les objets ajoutés en K04.

```bash
kubectl delete pod/temoin service/temoin deployment/monolith -n cloudshop
kubectl get deployments,services -n cloudshop
```
