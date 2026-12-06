.PHONY: setup check test run app clean
setup:
	pip install -r requirements.txt
	cp scripts/check_no_private.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
check:
	bash scripts/check_no_private.sh && pytest -q
test:
	pytest -q
run:
	python analyses/$(A)/run.py
app:
	streamlit run app/streamlit_app.py
