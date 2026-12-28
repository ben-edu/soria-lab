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
docker context ls
k3d cluster list
docker ps
ss -lnt
free -h
df -h
```

Vérifier le moteur Docker local et l'absence de redirection vers un moteur distant. Ne pas créer un cluster du même nom ni prendre un port déjà utilisé. Si cloudshop-k8s existe, l'identifier : ne pas le supprimer pour suivre le TP ; vérifier les trois nodes si c'est bien le lab. Avant création, le port TCP 16443 doit être libre. Le repère de dimensionnement du scénario d'origine est 6 vCPU, environ 6 GiB de RAM **disponible**, 30 GiB d'espace disque libre ; il ne constitue pas un minimum universel ni une garantie. Les nœuds et CloudShop partagent les ressources de l'hôte. En cas de manque, arrêter et choisir un lab adapté.

## 2. Créer le cluster

```bash
k3d cluster create --config cluster.yaml
k3d cluster list
docker ps
```

Attendu : cloudshop-k8s, un server, deux agents et un conteneur auxiliaire serverlb. Ne pas confondre les conteneurs Docker représentant les nœuds et leurs conteneurs applicatifs exécutés par containerd. K3d attend la préparation avec le délai prévu ; si échec, vérifier l'état et les logs avant de réessayer.

## 3. Connecter kubectl via sa configuration standard

Le kubeconfig indique à kubectl l'adresse du serveur, l'identité à utiliser et le contexte courant. Sur ce poste de lab, utiliser `~/.kube/config`, l'emplacement standard, pour éviter de répéter un export de variable.

```bash
mkdir -p ~/.kube
ls -la ~/.kube
```

Si `KUBECONFIG` impose déjà un autre fichier, conserver celui-ci, puis revenir une seule fois à l'emplacement standard avec `unset KUBECONFIG`. Si un ancien export est présent dans un fichier de démarrage Bash (par exemple ~/.bashrc ou ~/.profile), retirer seulement cette ligne avec nano et ouvrir un nouveau terminal. Ne supprimer aucun kubeconfig.

Si `~/.kube/config` existe, identifier son origine et ses contextes avec `kubectl config get-contexts`. Ne pas remplacer un fichier ou un lien inconnu. En l'absence de conflit de noms, sauvegarder la configuration avec `cp -i ~/.kube/config ~/.kube/config.bak`, puis `chmod 600 ~/.kube/config.bak`. Si un contexte k3d-cloudshop-k8s existe déjà, identifier le cluster avant de continuer.

Pour enregistrer l’accès au nouveau cluster dans le fichier standard :

```bash
k3d kubeconfig merge cloudshop-k8s -d
chmod 600 ~/.kube/config
kubectl config current-context
kubectl config view --minify
```

L'option -d demande une fusion dans la configuration par défaut, sans écraser les autres entrées non conflictuelles. Le contexte attendu est `k3d-cloudshop-k8s` et le serveur `https://127.0.0.1:16443`. Vérifier ces deux valeurs, puis seulement :

```bash
kubectl cluster-info
```

Ne pas utiliser --raw pour afficher le kubeconfig ; ne pas le publier ni le committer. Aucun export n'est nécessaire dans les prochains terminaux. Si plusieurs clusters sont configurés, `kubectl config get-contexts` liste leurs contextes et `kubectl config use-context k3d-cloudshop-k8s` sélectionne le lab. Vérifier le contexte et l'adresse à chaque changement.

## 4. Observer et interpréter

```bash
kubectl get nodes
kubectl get pods
kubectl get namespaces
kubectl get pods -n kube-system
kubectl get nodes -o wide
kubectl get pods -n kube-system -o wide
```

Attendu : trois Nodes Ready ; aucun Pod dans default sur le cluster neuf ; les Namespaces système sont présents ; CoreDNS et le provisioner local disponibles. Les Namespaces regroupent les objets, sans déterminer leur placement. Lire CONTAINER-RUNTIME et NODE. Les noms et les états réels peuvent varier.

En complément : `kubectl version` affiche les versions ; `kubectl get --raw /version` interroge directement l'API ; `kubectl auth can-i list nodes` demande si l'identité a le droit de lister les nœuds (yes dans le lab). Un Pod Running ou un objet accepté n'est pas une preuve de disponibilité métier. Ne pas chercher systématiquement etcd ou le scheduler sous forme de Pods : K3s intègre des composants du plan de contrôle dans son processus ; avec le server unique de ce YAML, son stockage par défaut est SQLite via Kine.

Conserver le cluster et les images CloudShop pour le prochain atelier, qui traitera les Pods et le déploiement. Aucun manifeste applicatif n'est appliqué ici. Ne supprimer aucune ressource existante. Si tu interromps le parcours, `k3d cluster stop cloudshop-k8s` arrête uniquement le cluster de lab identifié ; reprendre avec `k3d cluster start cloudshop-k8s`, puis contrôler le contexte et les nœuds. Les conteneurs Docker hors cluster restent indépendants.
