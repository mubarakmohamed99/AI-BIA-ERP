@echo off
echo === before ===
docker ps -a --format "{{.Names}} {{.Status}}"
echo.
echo === removing stopped containers (volumes preserved) ===
for %%C in (site_c_proj_db site_d_pay_db site_b_db site_a_db central_catalog_db postgres_db) do (
  docker rm %%C 2>&1
)
echo.
echo === after ===
docker ps -a --format "{{.Names}} {{.Status}}"
