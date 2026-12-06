#!/usr/bin/env bash
set -euo pipefail

target=${1:?Supply a database or PostgreSQL extension target.}
python=${2:-python}
test_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
suite="$test_dir/test_migrations.py"
pytest=("$python" -I -m pytest --import-mode=importlib -q --tb=short)

if [[ "$target" == sqlite ]]; then
    exec "${pytest[@]}" "$suite::test_migrations_use_native_alembic_commands[sqlite]"
fi

password="Db9$(openssl rand -hex 16)"
container_options=()
database=papilio
extension=""
case "$target" in
    postgresql|vector|postgis|permuteseq)
        container_port=5432
        container_options=(-e POSTGRES_USER=papilio -e "POSTGRES_PASSWORD=$password" -e POSTGRES_DB=papilio)
        ready=(pg_isready -h 127.0.0.1 -U papilio -d papilio)
        image=postgres:17-bookworm
        if [[ "$target" != postgresql ]]; then
            extension=$target
            case "$extension" in
                vector) image=pgvector/pgvector:pg17 ;;
                postgis) image=postgis/postgis:17-3.5 ;;
                permuteseq)
                    image=papilio-db/permuteseq:pg17-1.2.2
                    docker build --file "$test_dir/permuteseq.Dockerfile" --tag "$image" "$test_dir"
                    ;;
            esac
        fi
        ;;
    mysql|mariadb)
        container_port=3306
        image=mysql:8.4
        client=mysql
        if [[ "$target" == mariadb ]]; then
            image=mariadb:11.8
            client=mariadb
        fi
        container_options=(-e "MYSQL_ROOT_PASSWORD=$password" -e MYSQL_DATABASE=papilio
            -e MYSQL_USER=papilio -e "MYSQL_PASSWORD=$password")
        ready=(bash -c 'exec "$1" --protocol=tcp -h 127.0.0.1 -upapilio -p"$MYSQL_PASSWORD" papilio -N -e "SELECT 1"' _ "$client")
        ;;
    mssql)
        container_port=1433
        image=mcr.microsoft.com/mssql/server:2022-latest
        container_options=(--memory=3g -e ACCEPT_EULA=Y -e MSSQL_PID=Developer
            -e "MSSQL_SA_PASSWORD=$password")
        sqlcmd=(/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -l 3 -b)
        ready=("${sqlcmd[@]}" -P "$password" -Q 'SELECT 1')
        ;;
    oracle)
        container_port=1521
        image=gvenzl/oracle-free:23-slim-faststart
        container_options=(--memory=3g --shm-size=1g -e "ORACLE_PASSWORD=$password" -e APP_USER=papilio
            -e "APP_USER_PASSWORD=$password")
        ready=(healthcheck.sh)
        ;;
    *)
        printf 'Unknown live migration target: %s\n' "$target" >&2
        exit 2
        ;;
esac

container=$(docker run --rm -d --cpus=2 -p "127.0.0.1::$container_port" "${container_options[@]}" "$image")
trap 'docker rm -f "$container" >/dev/null 2>&1 || true' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
deadline=$((SECONDS + 180))
until docker exec "$container" "${ready[@]}" >/dev/null 2>&1; do
    if (( SECONDS >= deadline )); then
        docker logs --tail 30 "$container" >&2
        printf 'Database readiness timed out for %s.\n' "$target" >&2
        exit 1
    fi
    sleep 2
done

binding=$(docker port "$container" "$container_port/tcp")
port=${binding##*:}
case "$target" in
    postgresql|vector|postgis|permuteseq)
        if [[ -n "$extension" ]]; then
            database=papilio_clean
            docker exec "$container" psql -U papilio -d papilio -v ON_ERROR_STOP=1 \
                -c 'CREATE DATABASE papilio_clean TEMPLATE template0' >/dev/null
        fi
        url="postgresql+asyncpg://papilio:$password@127.0.0.1:$port/$database"
        ;;
    mysql|mariadb) url="$target+asyncmy://papilio:$password@127.0.0.1:$port/$database" ;;
    mssql)
        docker exec "$container" "${sqlcmd[@]}" -P "$password" -Q 'CREATE DATABASE papilio' >/dev/null
        url="mssql+aioodbc://sa:$password@127.0.0.1:$port/$database?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"
        ;;
    oracle) url="oracle+oracledb://papilio:$password@127.0.0.1:$port/?service_name=FREEPDB1" ;;
esac

export "PAPILIO_TEST_${target^^}_URL=$url"
if [[ -n "$extension" ]]; then
    "${pytest[@]}" "$suite" -k "prerequisites and $extension"
else
    "${pytest[@]}" "$suite::test_migrations_use_native_alembic_commands[$target]"
fi
