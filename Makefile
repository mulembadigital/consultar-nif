.PHONY: run test lint migrate check

run:
	uv run manage.py runserver

migrate:
	uv run manage.py migrate

test:
	uv run manage.py test apps.nif

lint:
	uv run ruff check .

check:
	uv run manage.py check
