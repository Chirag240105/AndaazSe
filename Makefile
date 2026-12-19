# Andaaz Se — common commands
SHELL := /bin/bash
BACKEND := backend
FRONTEND := frontend

.PHONY: help install lint test build deploy dev frontend-dev seed clean

help:
	@echo "make install       install python + node deps"
	@echo "make lint          validate python, yaml, json"
	@echo "make test          run backend tests"
	@echo "make build         sam build"
	@echo "make deploy        sam deploy (uses samconfig.toml)"
	@echo "make frontend-dev  vite dev server"
	@echo "make seed          create a job from a local video"
	@echo "make clean         remove build artifacts"

install:
	cd $(BACKEND) && pip install -r requirements-dev.txt
	cd $(FRONTEND) && npm install

lint:
	cd $(BACKEND) && python -m compileall -q src && \
	  python -c "import yaml,sys; yaml.safe_load(open('template.yaml')); print('template.yaml OK')" && \
	  python -c "import json; json.load(open('statemachine/pipeline.asl.json')); print('pipeline.asl.json OK')"
	python -c "import yaml; yaml.safe_load(open('integration/openapi.yaml')); print('openapi.yaml OK')"
	python -c "import json; [json.load(open(f'integration/samples/{n}')) for n in ['job_running.json','job_complete.json','job_failed.json','recipe_golden.json','transcript_hi.json']]; print('samples OK')"
	@echo "lint done"

test:
	cd $(BACKEND) && python -m pytest tests -q

build:
	cd $(BACKEND) && sam build

deploy:
	cd $(BACKEND) && sam deploy

frontend-dev:
	cd $(FRONTEND) && npm run dev

seed:
	cd $(BACKEND) && python scripts/seed_job.py

clean:
	rm -rf $(BACKEND)/.aws-sam $(BACKEND)/src/**/__pycache__ $(FRONTEND)/dist
