.DEFAULT_GOAL := help
.PHONY: help setup sync check format test build preview

help:
	@echo 'setup | check | test | build | preview'

sync:
	bun install --frozen-lockfile

setup: sync
	prek install

check:
	bun run check

format:
	bun run format

test:
	bun test

build:
	bun run build

preview: build
	python3 -m http.server 5318 --bind 127.0.0.1 --directory dist
