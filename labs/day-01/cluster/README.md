# CloudShop — créer et observer le cluster

Ce TP crée un cluster k3d **sur le moteur Docker local du laboratoire**. Il ne déploie pas CloudShop dans Kubernetes. Les conteneurs et images du TP Docker restent disponibles. La configuration reprend le scénario de référence : 1 server, 2 agents, API sur 127.0.0.1:16443, K3s v1.35.5-k3s1. Les trois nœuds sont des conteneurs Docker sur un même hôte ; ce n'est pas une HA physique.

[Installation de k3d et kubectl](../../../docs/installation-kubernetes.md) si nécessaire. Les étapes supposent un terminal Bash et un lab isolé.

## 1. Préparation et contrôle

Si le dépôt public a déjà été cloné, récupérer les nouveaux fichiers seulement en l'absence de modifications non résolues : depuis la racine, `git status`, puis `git pull --ff-only` si le dépôt est bien SORIA Lab et propre. Ne pas faire ce pull dans un pack privé existant. Si le lab n'est pas encore présent, le cloner selon le [README racine](../../../README.md).

```bash
cd ~/cloudshop-lab/labs/day-01/cluster
cat cluster.yaml
docker version
k3d version
kubectl version --client
docker context show
printenv DOCKER_HOST DOCKER_CONTEXT
docker context inspect
k3d cluster list
docker ps
ss -lnt
free -h
df -h "$HOME"
```

Vérifier le moteur Docker local et l'absence de redirection vers un moteur distant. Ne pas créer un cluster du même nom ni prendre un port déjà utilisé. Si cloudshop-k8s existe, l'identifier : ne pas le supprimer pour suivre le TP ; vérifier les trois nodes si c'est bien le lab. Avant création, le port TCP 16443 doit être libre. Le repère de dimensionnement du scénario d'origine est 6 vCPU, environ 6 GiB de RAM **disponible**, 30 GiB d'espace disque libre ; il ne constitue pas un minimum universel ni une garantie. Les nœuds et CloudShop partagent les ressources de l'hôte. En cas de manque, arrêter et choisir un lab adapté.

## 2. Créer le cluster

```bash
k3d cluster create --config cluster.yaml
k3d cluster list
docker ps
```

Attendu : cloudshop-k8s, un server, deux agents et un conteneur auxiliaire serverlb. Ne pas confondre les conteneurs Docker représentant les nœuds et leurs conteneurs applicatifs exécutés par containerd. K3d attend la préparation avec le délai prévu ; si échec, vérifier l'état et les logs avant de réessayer.

## 3. Connecter kubectl sans écraser une configuration existante

Une fois le cluster créé, utiliser un terminal dédié. Si `~/.cloudshop-kubeconfig` existe déjà, ne pas le recréer ni l'utiliser sans vérifier son origine ; ne pas suivre la première commande d'écriture. Si le chemin est absent (y compris lien symbolique), créer le fichier privé :

```bash
umask 077
(set -C; k3d kubeconfig get cloudshop-k8s > ~/.cloudshop-kubeconfig)
export KUBECONFIG="$HOME/.cloudshop-kubeconfig"
kubectl config current-context
kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}'
kubectl cluster-info
```

Le contexte attendu est `k3d-cloudshop-k8s` et le serveur `https://127.0.0.1:16443`. Vérifier ces deux valeurs avant d'appeler le serveur. Le fichier contient des informations de connexion sensibles ; ne pas l'afficher, le publier ni le committer. Ne pas utiliser une configuration inconnue. Dans un nouveau terminal, reprendre l'export et les vérifications, sans recréer le fichier.

Option uniquement pour un poste personnel dédié, si **aucune configuration Kubernetes par défaut n'existe** et que le fichier privé a bien été validé : créer un lien sans écraser un fichier existant, pour que kubectl retrouve automatiquement ce kubeconfig. Ne pas faire cela sur une machine multi-clusters.

```bash
mkdir -p ~/.kube
test ! -e ~/.kube/config && test ! -L ~/.kube/config && ln -s ~/.cloudshop-kubeconfig ~/.kube/config
unset KUBECONFIG
kubectl config current-context
kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}'
```

Si une protection échoue, rester sur le fichier dédié via l'export ; ne rien remplacer. Le lien ne contient pas les données d'authentification, mais pointe vers le fichier privé. Il ne faut ni le publier ni le déplacer dans le dépôt. L'état du cluster n'est pas modifié par ce choix de configuration du client.

## 4. Observer et interpréter

```bash
kubectl get nodes
kubectl get pods -n kube-system
kubectl get --raw /version
kubectl auth can-i list nodes
kubectl get nodes -o wide
kubectl get pods -n kube-system -o wide
```

Attendu : exactement trois Nodes Ready ; CoreDNS et le provisioner local disponibles ; images et runtime observés ; le droit list nodes vaut yes dans le lab ; placement de CoreDNS lu dans NODE. L'affichage réel varie (placements, versions reportées, noms de Pod, états d'installation). Un Pod Running ou un objet accepté n'est pas une preuve de disponibilité métier. Ne pas chercher systématiquement etcd ou le scheduler sous forme de Pods : K3s intègre des composants du plan de contrôle dans son processus ; avec le server unique de ce YAML, son stockage par défaut est SQLite via Kine.

Conserver le cluster et les images CloudShop pour le prochain atelier, qui traitera les Pods et le déploiement. Aucun manifeste applicatif n'est appliqué ici. Ne supprimer aucune ressource existante. Si tu interromps le parcours, `k3d cluster stop cloudshop-k8s` arrête uniquement le cluster de lab identifié ; reprendre avec `k3d cluster start cloudshop-k8s`, puis contrôler le contexte et les nœuds. Les conteneurs Docker hors cluster restent indépendants.
