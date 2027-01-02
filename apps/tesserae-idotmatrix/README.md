# Tesserae iDotMatrix bridge

Runs the Go bridge on `cluster-node-3`, where it can connect to the host
BlueZ service through `/run/dbus/system_bus_socket`. The token is persisted in
`/var/lib/tesserae-idotmatrix` on that node. Istio injects a sidecar so the pod
can reach Tesserae through the cluster's strict mTLS policy; a source-specific
authorization rule is defined in `apps/tesserae/istio-security.yaml`.

The pairing code is intentionally not stored in Git. Before Flux starts the
deployment for the first time, create the namespace and Secret from the
Tesserae REST API pairing code:

```sh
kubectl create namespace tesserae-idotmatrix
kubectl -n tesserae-idotmatrix create secret generic tesserae-idotmatrix-credentials \
  --from-literal=pairing-code='YOUR_TESSERAE_PAIRING_CODE'
```

If Flux has already started the pod without the Secret, restart the Deployment
after creating it so the container receives the pairing code:

```sh
kubectl -n tesserae-idotmatrix rollout restart deployment/tesserae-idotmatrix
```

Flux manages the namespace and deployment from `apps/kustomization.yaml`. After
the bridge registers successfully, it saves its device token on the Pi and
does not need the pairing code again. The optional Secret reference allows the
deployment to keep running if the pairing Secret is removed later.

If the GHCR package is private, configure an image pull Secret for this
namespace or make the package public in GitHub package settings.
