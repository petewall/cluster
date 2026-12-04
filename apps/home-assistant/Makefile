SHELL := /bin/bash

## 1Password entries for integration credentials (edit as needed).
ALEXA_DEVICES_OP :=
ICLOUD_OP :=
ECOBEE_OP :=
DECORA_WIFI_OP :=
SYNOLOGY_DSM_OP :=
TPLINK_OP :=
TUYA_OP :=

SECRETS := \
	integrations/unifiprotect-secret.yaml

.PHONY: all
all: $(SECRETS)

##@ UniFi Protect
# Reads username/password from 1Password and creates a SealedSecret.
UNIFI_OP := op://Lab/Home Assistant Unifi Account
UNIFI_USERNAME = $(shell op read --account my.1password.com "$(UNIFI_OP)/username")
UNIFI_PASSWORD = $(shell op read --account my.1password.com "$(UNIFI_OP)/password")

integrations/unifiprotect-secret.yaml:
	kubectl create secret generic unifi \
		--namespace home-assistant \
		--from-literal=username="$(UNIFI_USERNAME)" \
		--from-literal=password="$(UNIFI_PASSWORD)" \
		--dry-run=client -o yaml | \
	kubeseal --cert ../../sealed-secrets.cert --format yaml > $@
