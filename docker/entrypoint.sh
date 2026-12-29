#!/bin/sh
set -e

# Turn this on for one service only, so that replicas do not migrate at the same time.
if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
  flask --app wsgi db upgrade
fi

exec "$@"
