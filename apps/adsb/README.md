# ADS-B receiver

Runs `readsb` through the SDR-Enthusiasts ultrafeeder image and sends its Beast
output to the Flightradar24 feeder sidecar. Both containers share one pod and
are pinned to `cluster-node-3`; the ultrafeeder container receives the host USB
bus so the RTL-SDR stays available across reconnects.

Before the pod can start, generate `adsb-station-config.yaml` from 1Password and
commit the resulting SealedSecret:

```bash
make -C apps/adsb
```

The Makefile reads the sharing key from
`op://Lab/Flightradar24 Sharing Key/password` and parses the YAML in
`op://Lab/Home Location/notesPlain` for `.home.latitude`, `.home.longitude`,
and `.home.altitude`. Set the altitude in that note to `1162ft` for ground level
at the stored coordinates; the Makefile uses the stored value as-is.

The source values are read directly from 1Password and piped through `kubeseal`;
only the encrypted SealedSecret is written to disk. `T-KRST16` is the FR24
data-sharing device ID associated with the sharing key and is not a feeder
configuration field.

The FR24 web interface listens on pod port `8754`. To inspect it locally:

```bash
sudo microk8s kubectl -n adsb port-forward deployment/adsb-receiver 8754:8754
```

Then open `http://127.0.0.1:8754`.
