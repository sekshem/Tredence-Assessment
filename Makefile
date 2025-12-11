.PHONY: install run test lint format docker-build docker-up docker-down clean

install:
	pip install -r requirements.txt
	pip install -r dev-requirements.txt

run:
	uvicorn app.main:app --reload

test:
	pytest

lint:
	ruff check app tests
	black --check app tests

format:
	black app tests
	ruff check --fix app tests

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

clean:
	find . -type d -name __pycache__ -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -r {} +
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf dist
	rm -rf build

