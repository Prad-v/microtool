NS ?= microtool
IMAGE_TAG ?= dev
HELM ?= helm
KUBECTL ?= kubectl
COMPOSE ?= docker compose

# Default target: deploy all components (assumes images already present or pulled)
.PHONY: deploy
deploy: ns deploy-temporal deploy-api deploy-workers deploy-portal migrate

.PHONY: ns
ns:
	$(KUBECTL) get ns $(NS) >/dev/null 2>&1 || $(KUBECTL) create ns $(NS)

# Build and load images into kind (local dev). Uses current kube context name by default.
.PHONY: kind-load
kind-load:
	docker build -t workflow-api:$(IMAGE_TAG) ./backend
	docker build -t workflow-portal:$(IMAGE_TAG) ./frontend
	docker build -t workflow-workers:$(IMAGE_TAG) ./backend
	kind load docker-image workflow-api:$(IMAGE_TAG) --name $${KIND_CLUSTER:-$$(kubectl config current-context | sed 's/^kind-//')}
	kind load docker-image workflow-portal:$(IMAGE_TAG) --name $${KIND_CLUSTER:-$$(kubectl config current-context | sed 's/^kind-//')}
	kind load docker-image workflow-workers:$(IMAGE_TAG) --name $${KIND_CLUSTER:-$$(kubectl config current-context | sed 's/^kind-//')}

.PHONY: deploy-temporal
deploy-temporal: ns
	-$(HELM) repo remove temporal >/dev/null 2>&1 || true
	$(HELM) repo add temporal https://temporalio.github.io/helm-charts
	$(HELM) repo update
	$(HELM) dependency update infra/helm/temporal
	$(HELM) upgrade --install temporal infra/helm/temporal \
		-n $(NS) \
		-f infra/helm/temporal/values-dev.yaml \
		--wait

.PHONY: deploy-api
deploy-api: ns
	$(HELM) upgrade --install workflow-api infra/helm/workflow-api \
		-n $(NS) \
		-f infra/helm/workflow-api/values-dev.yaml \
		--set image.tag=$(IMAGE_TAG) \
		--wait

.PHONY: deploy-workers
deploy-workers: ns
	$(HELM) upgrade --install workflow-workers infra/helm/workers \
		-n $(NS) \
		-f infra/helm/workers/values-dev.yaml \
		--set image.tag=$(IMAGE_TAG) \
		--wait

.PHONY: deploy-portal
deploy-portal: ns
	$(HELM) upgrade --install workflow-portal infra/helm/workflow-portal \
		-n $(NS) \
		-f infra/helm/workflow-portal/values-dev.yaml \
		--set image.tag=$(IMAGE_TAG) \
		--wait

.PHONY: migrate
migrate:
	$(KUBECTL) -n $(NS) exec deploy/workflow-api -- alembic upgrade head

.PHONY: test-backend
test-backend:
	$(COMPOSE) run --rm tests-backend

.PHONY: test-frontend
test-frontend:
	$(COMPOSE) run --rm tests-frontend

.PHONY: port-api
port-api:
	$(KUBECTL) -n $(NS) port-forward svc/workflow-api 8000:8000

.PHONY: port-portal
port-portal:
	$(KUBECTL) -n $(NS) port-forward svc/workflow-portal 3000:80

