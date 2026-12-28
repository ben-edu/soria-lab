# Outils Kubernetes du laboratoire CloudShop

La création du cluster local nécessite Docker Engine en fonctionnement, Git, curl et un hôte Linux de laboratoire. [Installer Docker](installation-docker.md) si nécessaire. Les outils de référence sont k3d v5.9.0 et kubectl v1.35.5 ; l'image K3s v1.35.5-k3s1 est fixée dans [cluster.yaml](../labs/day-01/cluster/cluster.yaml). Ces versions sont choisies pour reproduire le scénario, pas parce qu'elles seraient nécessairement les dernières.

## Vérifier avant d'installer

```bash
docker version
k3d version
kubectl version --client
uname -m
```

Si les outils sont déjà présents et compatibles, ne pas les réinstaller. Le client kubectl doit être à une version mineure au maximum du serveur Kubernetes (1.35 dans cette configuration). Pour un autre outil/version de cluster, vérifier la compatibilité au lieu d'écraser une installation existante.

## Installation des binaires sur Linux

Utiliser un terminal Bash, Internet et les droits d'installation. Le TP de référence utilise Linux amd64 ; arm64 est une variante possible si les images et le moteur la prennent en charge, à vérifier sur la machine. Ne pas exécuter des binaires pour une autre architecture. Dans la suite, choisir **une seule** valeur :

```bash
ARCH=amd64
```

Pour Linux aarch64, à la place : `ARCH=arm64`. Sur une autre architecture, consulter les téléchargements officiels.

Créer un répertoire temporaire privé pour ne pas écraser de fichiers de travail :

```bash
cd "$(mktemp -d)"
```

### k3d

Les binaires viennent de la [publication officielle v5.9.0](https://github.com/k3d-io/k3d/releases/tag/v5.9.0). Télécharger le binaire et le fichier de sommes de contrôle :

```bash
curl -fLO "https://github.com/k3d-io/k3d/releases/download/v5.9.0/k3d-linux-$ARCH"
curl -fLO https://github.com/k3d-io/k3d/releases/download/v5.9.0/checksums.txt
sed 's#_dist/##' checksums.txt | sha256sum -c --ignore-missing
```

La commande doit afficher `k3d-linux-amd64: OK` (ou arm64). Elle normalise le préfixe du fichier des sommes et ne vérifie que le binaire téléchargé. Si la somme n'est pas valide ou si aucune ligne OK n'apparaît, arrêter. Installer uniquement si le binaire n'est pas déjà installé :

```bash
sudo install -m 0755 "k3d-linux-$ARCH" /usr/local/bin/k3d
k3d version
```

### kubectl

Source : [installation officielle Kubernetes sur Linux](https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/).

```bash
curl -fLO "https://dl.k8s.io/release/v1.35.5/bin/linux/$ARCH/kubectl"
curl -fLO "https://dl.k8s.io/release/v1.35.5/bin/linux/$ARCH/kubectl.sha256"
echo "$(cat kubectl.sha256)  kubectl" | sha256sum -c
```

Attendu : `kubectl: OK`. En cas d'échec, arrêter. Installer uniquement si nécessaire, sans écraser un binaire existant.

```bash
sudo install -m 0755 kubectl /usr/local/bin/kubectl
kubectl version --client
```

Revenir ensuite au [TP de création du cluster](../labs/day-01/cluster/README.md).
