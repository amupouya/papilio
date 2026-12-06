#!/usr/bin/env bash
set -euo pipefail

backend=${1:?Supply a Tortoise database backend.}
python=${2:-python}
test_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PAPILIO_TEST_TORTOISE_BACKEND=$backend
pytest=("$python" -I -m pytest --import-mode=importlib -q --tb=short "$test_dir")

if [[ "$backend" == sqlite ]]; then
    exec "${pytest[@]}"
fi

password="Db9$(openssl rand -hex 12)"
database=papilio
user=papilio
options=()
case "$backend" in
    postgresql)
        image=postgres:17-bookworm
        container_port=5432
        scheme=postgres
        options=(-e POSTGRES_USER=papilio -e "POSTGRES_PASSWORD=$password"
            -e POSTGRES_DB=papilio)
        ready=(pg_isready -h 127.0.0.1 -U papilio -d papilio)
        ;;
    mysql|mariadb)
        container_port=3306
        scheme=mysql
        image=mysql:8.4
        command=mysql
        if [[ "$backend" == mariadb ]]; then
            image=mariadb:11.8
            command=mariadb
        fi
        options=(-e "MYSQL_ROOT_PASSWORD=$password" -e MYSQL_DATABASE=papilio
            -e MYSQL_USER=papilio -e "MYSQL_PASSWORD=$password")
        ready=(bash -c 'exec "$1" --protocol=tcp -h 127.0.0.1 -upapilio -p"$MYSQL_PASSWORD" papilio -N -e "SELECT 1"' _ "$command")
        ;;
    mssql)
        image=mcr.microsoft.com/mssql/server:2022-latest
        container_port=1433
        scheme=mssql
        user=sa
        options=(-e ACCEPT_EULA=Y -e MSSQL_PID=Developer -e "MSSQL_SA_PASSWORD=$password")
        sqlcmd=(/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -l 3 -b -P "$password")
        ready=("${sqlcmd[@]}" -Q 'SELECT 1')
        driver=${TORTOISE_MSSQL_ODBC_DRIVER:-ODBC Driver 18 for SQL Server}
        query="?driver=${driver// /%20}&TrustServerCertificate=yes"
        ;;
    oracle)
        image=gvenzl/oracle-free:23-slim-faststart
        container_port=1521
        scheme=oracle
        database=FREEPDB1
        options=(--shm-size=1g -e "ORACLE_PASSWORD=$password"
            -e APP_USER=papilio -e "APP_USER_PASSWORD=$password")
        ready=(healthcheck.sh)
        driver=${TORTOISE_ORACLE_ODBC_DRIVER:?Set the registered Oracle ODBC driver name.}
        query="?driver=${driver// /%20}"
        ;;
    *)
        printf 'Unknown Tortoise backend: %s\n' "$backend" >&2
        exit 2
        ;;
esac

container=$(docker run --rm -d --cpus=2 -p "127.0.0.1::$container_port" "${options[@]}" "$image")
trap 'docker rm -f "$container" >/dev/null 2>&1 || true' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
deadline=$((SECONDS + 180))
until docker exec "$container" "${ready[@]}" >/dev/null 2>&1; do
    if (( SECONDS >= deadline )); then
        docker logs --tail 30 "$container" >&2
        exit 1
    fi
    sleep 2
done

if [[ "$backend" == mssql ]]; then
    docker exec "$container" "${sqlcmd[@]}" -Q 'CREATE DATABASE papilio' >/dev/null
fi
binding=$(docker port "$container" "$container_port/tcp")
url="$scheme://$user:$password@$binding/$database${query:-}"
export "PAPILIO_TEST_TORTOISE_${backend^^}_URL=$url"
"${pytest[@]}"
