.PHONY: setup check test run evidence forecast app clean
setup:
	pip install -r requirements.txt
	cp scripts/check_no_private.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
check:
	bash scripts/check_no_private.sh && pytest -q
test:
	pytest -q
run:
	python analyses/$(A)/run.py
evidence:
	python analyses/02_mri_trend/evidence.py
forecast:
	python analyses/02_mri_trend/forecast.py
app:
	streamlit run app/streamlit_app.py
