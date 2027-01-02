# Tesserae iDotMatrix bridge

Runs the Go bridge in the existing `tesserae` namespace on `cluster-node-3`,
where it can connect to the host BlueZ service through
`/run/dbus/system_bus_socket`. The token is persisted in
`/var/lib/tesserae-idotmatrix` on that node. Istio scopes the bridge to the
Tesserae service, and a NetworkPolicy limits network egress to the Tesserae
server, DNS, and Istio control plane. A source-specific authorization rule
lets the bridge call Tesserae through strict mTLS.

The pairing code is intentionally not stored in Git. Create a Secret in the
existing `tesserae` namespace from the Tesserae REST API pairing code before
the first pairing attempt:

```sh
kubectl -n tesserae create secret generic tesserae-idotmatrix-credentials \
  --from-literal=pairing-code='YOUR_TESSERAE_PAIRING_CODE'
```

Kubernetes Secrets are namespace-scoped. If you created the pairing Secret in
the previous `tesserae-idotmatrix` namespace, create it again in `tesserae`;
Flux will remove the old namespace during consolidation.

If Flux has already started the pod without the Secret, restart the Deployment
after creating it so the container receives the pairing code:

```sh
kubectl -n tesserae rollout restart deployment/tesserae-idotmatrix
```

Flux manages the bridge alongside the Tesserae server from
`apps/tesserae/kustomization.yaml`. After it registers successfully, the bridge
saves its device token on the Pi and does not need the pairing code again. The
optional Secret reference allows it to keep running if the pairing Secret is
removed later.

If the GHCR package is private, configure an image pull Secret for this
`tesserae` namespace or make the package public in GitHub package settings.
