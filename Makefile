lint:
	poetry run pre-commit run -a

test:
	poetry run python -m unittest discover -v

coverage:
	poetry run coverage erase
	poetry run coverage run -m unittest discover
	poetry run coverage report
	poetry run coverage json -o coverage.json

coverage_missing:
	$(MAKE) coverage

docs:
	poetry run mkdocs build --strict --site-dir build/docs
