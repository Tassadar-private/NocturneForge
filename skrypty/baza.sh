#!/usr/bin/env bash
# Lokalna baza NocturneForge. Użycie z głównego folderu projektu:
#   bash skrypty/baza.sh start            pierwsze uruchomienie i każde następne
#   bash skrypty/baza.sh strona           strona na http://127.0.0.1:8002
#   bash skrypty/baza.sh kopia            kopia bazy do lokalne/kopie/
#   bash skrypty/baza.sh proba            sprawdza, czy ostatnia kopia da się odtworzyć
#   bash skrypty/baza.sh odtworz PLIK     zastępuje bazę kopią (pyta o zgodę)
#   bash skrypty/baza.sh stop             zatrzymuje bazę, dane zostają
set -euo pipefail
cd "$(dirname "$0")/.."

ENV_PLIK=lokalne/baza.env
KOPIE=lokalne/kopie
PY="${NF_PYTHON:-$HOME/.venvs/nocturneforge/bin/python}"

blad() { echo "BŁĄD: $*" >&2; exit 1; }
dc() { docker compose --env-file "$ENV_PLIK" -f docker/compose.dev.yml "$@"; }
zmienna() { sed -n "s/^$1=//p" "$ENV_PLIK"; }

sprawdz_dockera() {
  command -v docker >/dev/null || blad "Nie ma Dockera. Zainstaluj: sudo apt install docker.io docker-compose-v2"
  docker compose version >/dev/null 2>&1 || blad "Brakuje docker compose. Zainstaluj: sudo apt install docker-compose-v2"
  docker info >/dev/null 2>&1 || blad "Docker nie działa albo nie masz do niego dostępu. Wykonaj: sudo usermod -aG docker \$USER i uruchom laptop ponownie."
}

sprawdz_env() { [ -f "$ENV_PLIK" ] || blad "Najpierw uruchom: bash skrypty/baza.sh start"; }

sprawdz_pythona() {
  [ -x "$PY" ] || blad "Nie ma środowiska Pythona: $PY"
  if ! "$PY" -c "import django, axes, psycopg, dotenv" 2>/dev/null; then
    echo "Doinstalowuję brakujące pakiety Pythona…"
    "$PY" -m pip install -q -r requirements/web.txt
  fi
}

start() {
  sprawdz_dockera
  sprawdz_pythona
  mkdir -p "$KOPIE"; chmod 700 lokalne "$KOPIE"
  if [ ! -f "$ENV_PLIK" ]; then
    if docker volume inspect nocturneforge-dev_dane >/dev/null 2>&1; then
      blad "Dane bazy istnieją, ale brakuje $ENV_PLIK z hasłem. Przywróć ten plik."
    fi
    (umask 077; {
      echo "# Utworzone przez skrypty/baza.sh. Nie wysyłaj do repozytorium."
      echo "DB_NAME=chalice_of_fire"
      echo "DB_USER=nocturneforge"
      echo "DB_PASSWORD=$("$PY" -c 'import secrets; print(secrets.token_hex(24))')"
      echo "DB_HOST=127.0.0.1"
      echo "DB_PORT=${DB_PORT:-5433}"
    } > "$ENV_PLIK")
    echo "Hasło bazy wylosowane i zapisane w $ENV_PLIK (tylko na tym laptopie)."
  fi
  echo "Uruchamiam bazę (za pierwszym razem pobieranie trwa kilka minut)…"
  dc up -d --wait
  "$PY" web/manage.py check --database default
  "$PY" web/manage.py migrate --noinput
  if [ "$("$PY" web/manage.py shell -v 0 -c 'from django.contrib.auth import get_user_model as g; print(g().objects.filter(is_superuser=True).exists())')" != "True" ]; then
    echo; echo "Teraz Twoje konto właściciela. Hasła nie widać podczas wpisywania. E-mail możesz pominąć (Enter)."
    "$PY" web/manage.py createsuperuser
  fi
  echo; echo "Gotowe. Stronę włączysz tak: bash skrypty/baza.sh strona"
}

kopia() {
  sprawdz_env; sprawdz_dockera; mkdir -p "$KOPIE"
  local plik="$KOPIE/$(date +%Y-%m-%d_%H%M%S).dump"
  (umask 077; dc exec -T baza pg_dump -U "$(zmienna DB_USER)" -d "$(zmienna DB_NAME)" -Fc > "$plik.tmp") \
    || { rm -f "$plik.tmp"; blad "Kopia się nie udała."; }
  mv "$plik.tmp" "$plik"
  echo "Kopia: $plik"
}

proba() {
  sprawdz_env; sprawdz_dockera
  local plik; plik=$(ls -1 "$KOPIE"/*.dump 2>/dev/null | tail -1) || true
  [ -n "$plik" ] || blad "Nie ma kopii. Najpierw: bash skrypty/baza.sh kopia"
  local u; u=$(zmienna DB_USER)
  dc exec -T baza dropdb -U "$u" --if-exists nf_proba
  dc exec -T baza createdb -U "$u" nf_proba
  local wynik=0
  dc exec -T baza pg_restore -U "$u" -d nf_proba --exit-on-error < "$plik" || wynik=1
  if [ $wynik = 0 ]; then
    echo "Kopia $plik jest dobra. Kont w kopii: $(dc exec -T baza psql -U "$u" -d nf_proba -Atc 'select count(*) from auth_user')"
  fi
  dc exec -T baza dropdb -U "$u" nf_proba
  [ $wynik = 0 ] || blad "Kopii $plik nie da się odtworzyć."
}

odtworz() {
  sprawdz_env; sprawdz_dockera
  local plik="${1:-}"; [ -f "$plik" ] || blad "Podaj plik kopii, np. $KOPIE/2027-01-01_120000.dump"
  read -r -p "Obecna baza zostanie zastąpiona kopią $plik. Wpisz TAK: " odp
  [ "$odp" = "TAK" ] || blad "Przerwano, nic nie zmieniono."
  echo "Najpierw kopia obecnego stanu:"; kopia
  dc exec -T baza pg_restore -U "$(zmienna DB_USER)" -d "$(zmienna DB_NAME)" --clean --if-exists --single-transaction < "$plik"
  echo "Odtworzono z $plik."
}

case "${1:-}" in
  start) start ;;
  strona) sprawdz_env; sprawdz_pythona; exec "$PY" web/manage.py runserver "127.0.0.1:${NF_PORT:-8002}" ;;
  kopia) kopia ;;
  proba) proba ;;
  odtworz) shift; odtworz "$@" ;;
  stop) sprawdz_env; sprawdz_dockera; dc stop ;;
  *) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
