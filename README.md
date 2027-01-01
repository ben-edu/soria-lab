# SORIA Lab — CloudShop

Travaux pratiques publics de SORIA Academy. CloudShop est une boutique fictive : Catalogue affiche les produits, Commandes calcule le prix. Aucun paiement ni compte client. Les versions 1.0/1.1 n’archivent pas les commandes ; la version 1.2 du TP Kubernetes 7 les stocke dans PostgreSQL. Le code est fourni pour apprendre à conteneuriser et orchestrer, pas pour apprendre Python.

## Préparer son environnement

Un hôte Linux de laboratoire (machine physique ou virtuelle), Docker Engine, Docker Compose v2, Git, curl et un navigateur local. Ubuntu Desktop est un choix simple, mais pas obligatoire. Utiliser une distribution prise en charge par Docker et une architecture compatible avec l'image de base des Dockerfiles (le TP de référence utilise Linux amd64). Voir [installation de Docker](docs/installation-docker.md). Ne pas travailler sur un moteur de production ou distant.

Si le laboratoire est déjà préparé, ne pas réinstaller Docker, ne pas cloner par-dessus un répertoire existant et ne pas reconstruire des images validées. Contrôler le contenu existant et les références d'images avec le responsable de l'environnement. Les commandes ci-dessous supposent une installation locale neuve pour le TP.

```bash
git clone https://github.com/ben-edu/soria-lab.git ~/cloudshop-lab
cd ~/cloudshop-lab/labs/cloudshop
ls
```

Le répertoire contient `app/`, les trois Dockerfiles et `compose.yaml`. Pour retrouver la révision utilisée, noter `git rev-parse --short HEAD`. Ne pas mettre à jour le code pendant un TP en cours.

```bash
docker context show
docker version
docker compose version
docker ps -a
docker image ls
docker network ls
ss -lnt
```

Vérifier que le moteur est local, que les ports TCP 18080/18081, les noms cloudshop-monolith/cloudshop-catalogue/cloudshop-commandes, le projet Compose cloudshop-bridge et le réseau cloudshop-lab sont libres (ou que ce sont bien les ressources du TP déjà préparé). En cas de conflit, s'arrêter ; ne supprimer aucune ressource inconnue. Vérifier également `docker compose ls -a`. Ne pas réaffecter un tag existant et validé à un autre contenu.

## 1. Monolithe

```bash
cat Dockerfile.monolith
docker build -f Dockerfile.monolith -t cloudshop-monolith:1.0 .
docker run -d --name cloudshop-monolith --label training.cloudshop=true -p 127.0.0.1:18080:8080 cloudshop-monolith:1.0
docker ps
```

Un Dockerfile fabrique une image ; run crée et démarre un conteneur. L'adresse locale protège le lab d'une exposition volontaire au réseau extérieur. Ouvrir http://127.0.0.1:18080 sur la machine qui exécute Docker. Choisir Clavier, quantité 2, Commander : 50 € attendu. Pour observer le contrat HTTP :

```bash
curl http://localhost:18080/api/products
docker logs cloudshop-monolith
docker exec cloudshop-monolith hostname
```

Le catalogue renvoie P01, P02 et P03 ; les logs sont les événements JSON du programme ; hostname identifie le conteneur.

## 2. Microservices

```bash
cat Dockerfile.catalogue
cat Dockerfile.commandes
docker build -f Dockerfile.catalogue -t cloudshop-catalogue:1.0 .
docker build -f Dockerfile.commandes -t cloudshop-commandes:1.0 .
docker image ls
docker compose config
docker compose up -d
docker compose ps
```

Catalogue contient l'interface et appelle le service Commandes sur le réseau Compose, par DNS `commandes:8080`. Seul Catalogue est publié, sur http://127.0.0.1:18081. Le monolithe reste accessible en 18080. Refaire la même commande (50 € attendu). Les références 1.0 restent compatibles avec les noms du futur lab Kubernetes ; elles ne sont pas un certificat d'identité avec un pack prévalidé.

## 3. Panne et reprise

```bash
docker compose stop commandes
docker compose ps -a
```

Le catalogue doit rester lisible, une nouvelle commande doit échouer (HTTP 503). Puis :

```bash
docker compose start commandes
docker compose logs commandes
```

Attendre le démarrage et vérifier que la même commande retourne à 50 € (HTTP 200). Pour vérifier un statut précis :

```bash
curl -i -H 'Content-Type: application/json' -d '{"product_id":"P01","quantity":2}' http://localhost:18081/api/orders
```

Les codes et montants indiqués sont les résultats attendus. L'atelier inclut une vérification automatique en CI ; chaque machine doit être vérifiée pour elle-même.

## Fin de l'atelier

Pour poursuivre vers Kubernetes, conserver les images et les conteneurs du TP tant que la leçon suivante le demande. Si tu veux libérer les deux ports sans effacer les images ni les conteneurs, depuis ce répertoire :

```bash
docker compose stop
docker stop cloudshop-monolith
```

Ne pas utiliser de nettoyage global. Les conteneurs arrêtés conservent leurs noms ; au retour, démarrer les ressources existantes plutôt que les recréer.

Les fichiers CloudShop proviennent du scénario pédagogique SORIA ; aucune ressource administrative, clé d'accès, configuration privée ou document de formateur n'est distribué.

## Suite — Kubernetes

Après le TP Docker, [installer k3d et kubectl](docs/installation-kubernetes.md) si nécessaire, puis [créer et comprendre le cluster CloudShop](labs/day-01/cluster/README.md). La configuration versionnée reproduit un server et deux agents, avec API locale. Puis [déployer et explorer CloudShop](labs/day-01/kubernetes/README.md) : import des images, namespace, manifeste, Pods Ready et test métier interne.

Poursuivre avec [la configuration de CloudShop : ConfigMap et Secret (K05)](labs/day-02/configuration/README.md) après le TP K04 sur les objets, les labels, les Services et la réconciliation.

Puis [faire évoluer CloudShop : scaling, auto-réparation, rolling update et rollback (K06)](labs/day-02/orchestration/README.md) à partir de la configuration de K05.

Après K06, [Kubernetes 7 : stockage et persistance](labs/day-03/storage/README.md) prolonge la boutique avec PostgreSQL et Commandes 1.2.

Après K07, [Kubernetes 8 : exploitation et diagnostic](labs/day-03/diagnostic/README.md) introduit une panne applicative contrôlée puis les demandes et limites des ressources, sans perdre les données.

### Kubernetes 9 — monitoring

[TP de supervision](labs/day-03/monitoring/README.md) : Metrics Server, kube-state-metrics, Prometheus, Grafana et HPA. Fin du parcours initial CloudShop.
