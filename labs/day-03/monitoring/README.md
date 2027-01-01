# K09 — Monitoring et supervision (fin du parcours initial)

Suite de K08, cluster de laboratoire CloudShop. Le dépôt ne contient aucun mot de passe utilisateur. Les manifests sont appliqués avec kubectl depuis ce répertoire, sans Helm ni script apprenant. Metrics Server est fourni par K3s ; vérifier sa disponibilité, ne pas le réinstaller en doublon.

- `kubectl create namespace cloudshop-metrics`
- `kubectl apply -f kube-state-metrics.yaml`
- `kubectl apply -f prometheus.yaml`
- Après choix d'un mot de passe privé de laboratoire: `read -s -p "Mot de passe Grafana : " GRAFANA_PASSWORD`, puis `kubectl create secret generic grafana-lab-auth --from-literal=password="$GRAFANA_PASSWORD" -n cloudshop-metrics`, puis `unset GRAFANA_PASSWORD`.
- `kubectl apply -f grafana.yaml`
- Dans deux terminaux dédiés : `kubectl port-forward svc/prometheus 19090:9090 -n cloudshop-metrics` et `kubectl port-forward svc/grafana 13000:3000 -n cloudshop-metrics`. Interfaces locales uniquement; utilisateur Grafana admin.
- HPA : `kubectl autoscale deployment catalogue --min=3 --max=5 --cpu=20% -n cloudshop`, `kubectl apply -f charge.yaml`, `kubectl get hpa -n cloudshop -w`. Arrêter le suivi avec Ctrl+C ; supprimer le Pod de charge, puis le HPA, puis rétablir les 3 répliques de Catalogue.
- Prometheus découvre les kubelets et les interroge via TLS et jeton de ServiceAccount. Les métriques des objets sont limitées à CloudShop côté kube-state-metrics. Grafana est provisionné avec une source Prometheus et quatre graphes. Les volumes emptyDir ne sont pas un stockage durable de supervision. La base et le PVC applicatifs sont conservés.
- Si l'on souhaite supprimer uniquement les outils de supervision après le TP : supprimer le RoleBinding et le Role kube-state-metrics dans cloudshop, puis le ClusterRoleBinding et ClusterRole cloudshop-prometheus, puis le namespace cloudshop-metrics. Ne pas supprimer le namespace CloudShop, ses PVC ni Metrics Server.

La trace distribuée (OpenTelemetry), les logs centralisés, les alertes, la rétention durable et GitOps restent des prolongements avancés, non des prérequis du parcours débutant.
