.PHONY: mig-dry mig-up mig-rev mig-stamp mig-check
ALEMBIC?=alembic.ini
ENV?=
PYSHOP_ROOT?=/var/www/pyshop
mig-dry:
	PYTHONPATH=$(PYSHOP_ROOT) $(ENV) alembic -c $(ALEMBIC) upgrade head --sql | sed -n '1,200p'
mig-up:
	PYTHONPATH=$(PYSHOP_ROOT) $(ENV) alembic -c $(ALEMBIC) upgrade head
mig-rev:
	@echo 'Usage: make mig-rev m="message"'
	PYTHONPATH=$(PYSHOP_ROOT) $(ENV) alembic -c $(ALEMBIC) revision --autogenerate -m "$(m)"
mig-stamp:
	@echo 'Usage: make mig-stamp r=<revision_id>'
	PYTHONPATH=$(PYSHOP_ROOT) $(ENV) alembic -c $(ALEMBIC) stamp "$(r)"
mig-check:
	set -e; 	H=$$(PYTHONPATH=$(PYSHOP_ROOT) $(ENV) alembic -c $(ALEMBIC) heads | awk '{print $$1}'); 	C=$$(PYTHONPATH=$(PYSHOP_ROOT) $(ENV) alembic -c $(ALEMBIC) current | awk '{print $$1}'); 	if [ -z "$$H" ]; then echo "No HEAD"; exit 1; fi; 	if [ "$$H" != "$$C" ]; then echo "DB not at HEAD: CUR=$$C HEAD=$$H"; exit 2; fi; 	N=$$(PYTHONPATH=$(PYSHOP_ROOT) $(ENV) alembic -c $(ALEMBIC) branches | wc -l); 	if [ "$$N" -ne 0 ]; then echo "Multiple heads"; exit 3; fi; 	PYTHONPATH=$(PYSHOP_ROOT) $(ENV) alembic -c $(ALEMBIC) revision --autogenerate -m ci-smoke >/dev/null 2>&1 || true; 	LAST=$$(ls -t migrations/versions/*.py 2>/dev/null | head -n1); 	if [ -n "$$LAST" ] && grep -Eq "op\.(create_|drop_|add_|alter_)" "$$LAST"; then echo "Autogen produced ops: $$LAST"; exit 4; fi; 	rm -f "$$LAST" 2>/dev/null || true; echo OK;
