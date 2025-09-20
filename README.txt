Install:
1) Upload this ZIP to /var/www/pyshop/
2) unzip euromart_migration_tooling_v2.zip -d .
3) chmod +x scripts/*.sh

Use:
- Dry run:   ./scripts/migrate_dry.sh
- Apply:     ./scripts/migrate.sh
- Check:     ./scripts/check_migrations.sh
- New rev:   make mig-rev m="your message"
