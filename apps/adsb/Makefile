SHELL := /bin/bash

.PHONY: all
all: adsb-station-config.yaml

##@ ADS-B station configuration (sealed for namespace `adsb`)
adsb-station-config.yaml:
	kubectl create secret generic adsb-station-config \
		--namespace adsb \
		--from-literal=fr24key="$$(op read --account my.1password.com 'op://Lab/Flightradar24 Sharing Key/password')" \
		--from-literal=lat="$$(op read --account my.1password.com 'op://Lab/Home Location/notesPlain' | yq -r '.home.latitude')" \
		--from-literal=long="$$(op read --account my.1password.com 'op://Lab/Home Location/notesPlain' | yq -r '.home.longitude')" \
		--from-literal=alt="$$(op read --account my.1password.com 'op://Lab/Home Location/notesPlain' | yq -r '.home.altitude')" \
		--dry-run=client -o yaml | \
	kubeseal --cert ../../sealed-secrets.cert --format yaml > $@
