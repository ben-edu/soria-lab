# Installer Docker Engine pour le laboratoire

Sur une machine de laboratoire Linux, vérifier d'abord `docker version`, `docker compose version` et `git --version`. Si Docker fonctionne déjà, conserver cette installation. Ne pas remplacer un environnement existant ou retirer des paquets sans comprendre l'impact.

## Ubuntu ou Debian

Choisir une version officiellement prise en charge par Docker : [Ubuntu](https://docs.docker.com/engine/install/ubuntu/), [Debian](https://docs.docker.com/engine/install/debian/). Les instructions suivantes concernent une installation neuve sur Ubuntu ou Debian, pas une distribution dérivée. Examiner d'abord `cat /etc/os-release` et les éventuels paquets en conflit (docker.io, docker-compose, containerd, runc, podman-docker). Si présents, lire les instructions de migration de la documentation officielle ; ne rien désinstaller à l'aveugle.

Ajouter Git, curl et les certificats, puis la clé de signature officielle et le dépôt APT correspondant :

```bash
sudo apt update
sudo apt install git curl ca-certificates
sudo install -m 0755 -d /etc/apt/keyrings
. /etc/os-release
sudo curl -fsSL "https://download.docker.com/linux/$ID/gpg" -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```

Créer la source APT uniquement si elle n'existe pas déjà. Le bloc utilise la distribution, le nom de version et l'architecture détectés localement. Copier le bloc complet :

```bash
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF_APT
Types: deb
URIs: https://download.docker.com/linux/$ID
Suites: ${UBUNTU_CODENAME:-$VERSION_CODENAME}
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF_APT
```

```bash
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

Docker Engine fournit le moteur, le client envoie les commandes, containerd gère l'exécution, Buildx construit les images et Compose gère les applications multi-conteneurs.

## Fedora

Sur une Fedora officiellement prise en charge, suivre [la documentation officielle](https://docs.docker.com/engine/install/fedora/). Les paquets Git et curl sont disponibles avec DNF.

```bash
sudo dnf install git curl dnf-plugins-core
sudo dnf config-manager addrepo --from-repofile https://download.docker.com/linux/fedora/docker-ce.repo
sudo dnf install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

Vérifier la clé de signature affichée contre celle de la documentation officielle. Pour toute autre distribution Linux, suivre [la méthode adaptée](https://docs.docker.com/engine/install/) et retrouver les mêmes prérequis, sans exécuter les commandes APT ou DNF d'un autre système.

## Utiliser le moteur local

Sur un poste de lab personnel, si nécessaire et uniquement après autorisation, ajouter son compte au groupe docker (ce groupe donne des privilèges équivalents à root). Ne jamais rendre le socket Docker accessible à tous. Voir [post-installation Linux](https://docs.docker.com/engine/install/linux-postinstall/).

```bash
sudo usermod -aG docker "$USER"
```

Se déconnecter et se reconnecter à la session Linux. Dans un terminal :

```bash
docker context show
docker context inspect
docker version
docker compose version
git --version
docker run --rm hello-world
```

Le contexte doit désigner le moteur local de laboratoire ; docker version doit afficher Client et Server. Compose doit être disponible. Le dernier test télécharge (si nécessaire) une image publique et la lance ; le conteneur de test est retiré après sa sortie. Aucun test de production n'est impliqué. Si la connexion échoue, vérifier le service et les droits, ne pas désactiver les protections.
