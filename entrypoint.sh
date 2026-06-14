#!/bin/sh
if [ -n "$GCP_CREDENTIALS_JSON" ]; then
    echo "$GCP_CREDENTIALS_JSON" > /tmp/gcp-credentials.json
    export GOOGLE_APPLICATION_CREDENTIALS=/tmp/gcp-credentials.json
fi
exec uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}
