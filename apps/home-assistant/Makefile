SHELL := /bin/bash

## 1Password entries (edit as needed).
HOME_ASSISTANT_ADMIN_OP := op://Lab/Home Assistant Admin
ALEXA_DEVICES_OP :=
ICLOUD_OP :=
ECOBEE_OP :=
DECORA_WIFI_OP :=
SYNOLOGY_DSM_OP :=
TPLINK_OP :=
TUYA_OP :=

SECRETS := \
	home-assistant-admin-secret.yaml \
	integrations/unifi-secret.yaml

.PHONY: all
all: $(SECRETS)

##@ Home Assistant admin bootstrap credentials
HOME_ASSISTANT_ADMIN_USERNAME = $(shell op read --account my.1password.com "$(HOME_ASSISTANT_ADMIN_OP)/username")
HOME_ASSISTANT_ADMIN_PASSWORD = $(shell op read --account my.1password.com "$(HOME_ASSISTANT_ADMIN_OP)/password")

home-assistant-admin-secret.yaml:
	kubectl create secret generic home-assistant-admin \
		--namespace home-assistant \
		--from-literal=username="$(HOME_ASSISTANT_ADMIN_USERNAME)" \
		--from-literal=password="$(HOME_ASSISTANT_ADMIN_PASSWORD)" \
		--dry-run=client -o yaml | \
	kubeseal --cert ../../sealed-secrets.cert --format yaml > $@


# Integrations


##@ TP-Link / KASA
# Reads credentials from 1Password and creates a SealedSecret.

TPLINK_OP := op://Private/TP-Link
TPLINK_USERNAME = $(shell op read --account my.1password.com "$(TPLINK_OP)/username")
TPLINK_PASSWORD = $(shell op read --account my.1password.com "$(TPLINK_OP)/password")

integrations/tplink-secret.yaml:
	kubectl create secret generic tplink \
		--namespace home-assistant \
		--from-literal=username="$(TPLINK_USERNAME)" \
		--from-literal=password="$(TPLINK_PASSWORD)" \
		--dry-run=client -o yaml | \
	kubeseal --cert ../../sealed-secrets.cert --format yaml > $@


##@ UniFi Protect
# Reads credentials from 1Password and creates a SealedSecret.
UNIFI_OP := op://Lab/Home Assistant Unifi Account
UNIFI_USERNAME = $(shell op read --account my.1password.com "$(UNIFI_OP)/username")
UNIFI_PASSWORD = $(shell op read --account my.1password.com "$(UNIFI_OP)/password")
UNIFI_API_KEY = $(shell op read --account my.1password.com "$(UNIFI_OP)/api key")

integrations/unifi-secret.yaml:
	kubectl create secret generic unifi \
		--namespace home-assistant \
		--from-literal=username="$(UNIFI_USERNAME)" \
		--from-literal=password="$(UNIFI_PASSWORD)" \
		--from-literal=api-key="$(UNIFI_API_KEY)" \
		--dry-run=client -o yaml | \
	kubeseal --cert ../../sealed-secrets.cert --format yaml > $@

##@ Ecobee
# Reads credentials from 1Password and creates a SealedSecret.

ECOBEE_OP := op://Private/Ecobee
ECOBEE_USERNAME = $(shell op read --account my.1password.com "$(ECOBEE_OP)/username")
ECOBEE_PASSWORD = $(shell op read --account my.1password.com "$(ECOBEE_OP)/password")

integrations/ecobee-secret.yaml:
	kubectl create secret generic ecobee \
		--namespace home-assistant \
		--from-literal=username="$(ECOBEE_USERNAME)" \
		--from-literal=password="$(ECOBEE_PASSWORD)" \
		--dry-run=client -o yaml | \
	kubeseal --cert ../../sealed-secrets.cert --format yaml > $@
