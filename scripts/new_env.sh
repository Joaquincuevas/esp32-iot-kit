#!/bin/sh
# Creates .env from .env.example with random secrets. Never touches an existing .env.
set -eu
cd "$(dirname "$0")/.."
if [ -e .env ]; then
  echo ".env already exists, keeping it"
  exit 0
fi
umask 077
while IFS= read -r line; do
  case "$line" in
    *=change-me*) printf '%s=%s\n' "${line%%=*}" "$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')" ;;
    *) printf '%s\n' "$line" ;;
  esac
done < .env.example > .env
echo "Created .env with random passwords"
