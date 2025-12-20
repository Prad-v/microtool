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

.PHONY: deploy-mcp
deploy-mcp: ns
	$(HELM) upgrade --install mcp-server infra/helm/mcp-server \
		-n $(NS) \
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
	$(KUBECTL) -n $(NS) exec deploy/workflow-api-api -- alembic upgrade head

.PHONY: test
test: test-backend test-frontend

.PHONY: test-all
test-all: test-backend test-frontend test-e2e

.PHONY: test-backend
test-backend:
	@echo "🧪 Running backend tests..."
	$(COMPOSE) build tests-backend
	$(COMPOSE) run --rm tests-backend

.PHONY: test-frontend
test-frontend:
	@echo "🧪 Running frontend unit tests..."
	$(COMPOSE) build tests-frontend
	$(COMPOSE) run --rm tests-frontend

.PHONY: test-e2e
test-e2e:
	@echo "🧪 Running E2E tests (requires port-forward running)..."
	cd frontend && npm run test:e2e

.PHONY: test-e2e-docker
test-e2e-docker:
	@echo "🧪 Running E2E tests in Docker..."
	$(COMPOSE) build tests-e2e
	$(COMPOSE) run --rm tests-e2e

.PHONY: port-api
port-api:
	$(KUBECTL) -n $(NS) port-forward svc/workflow-api 8000:8000

.PHONY: port-portal
port-portal:
	$(KUBECTL) -n $(NS) port-forward svc/workflow-portal 3000:80

.PHONY: deploy-metallb
deploy-metallb:
	$(KUBECTL) apply -f https://raw.githubusercontent.com/metallb/metallb/v0.14.9/config/manifests/metallb-native.yaml
	$(KUBECTL) wait --namespace metallb-system --for=condition=ready pod --selector=app=metallb --timeout=120s
	$(KUBECTL) apply -f infra/metallb/config.yaml

.PHONY: deploy-ingress
deploy-ingress:
	$(KUBECTL) apply -f infra/istio/

.PHONY: ingress-info
ingress-info:
	@echo "Ingress Gateway External IP:"
	@$(KUBECTL) get svc istio-ingressgateway -n istio-system -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
	@echo ""
	@echo ""
	@echo "Add these entries to /etc/hosts:"
	@echo "$$($(KUBECTL) get svc istio-ingressgateway -n istio-system -o jsonpath='{.status.loadBalancer.ingress[0].ip}') microtool.internal.example.com microtool-api.internal.example.com"
	@echo ""
	@echo "Access URLs:"
	@echo "  Portal: http://microtool.internal.example.com/"
	@echo "  API:    http://microtool-api.internal.example.com/docs"

.PHONY: mcp-server
mcp-server:
	@echo "🔌 Starting MCP Server (HTTP on port 9000)..."
	cd backend && API_BASE=http://localhost:8000 fastmcp run app/mcp_server.py:mcp --transport http --port 9000

.PHONY: mcp-dev
mcp-dev:
	@echo "🧪 Starting MCP Dev Server with Inspector..."
	cd backend && API_BASE=http://localhost:8000 fastmcp dev app/mcp_server.py:mcp

