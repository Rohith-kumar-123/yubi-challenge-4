.PHONY: test run bench benchmark-concurrency

test:
	python -m pytest -q

run:
	python -m pytest -q

bench:
	python -m scripts.benchmark_pipeline

benchmark-concurrency:
	python -m scripts.benchmark_concurrency
