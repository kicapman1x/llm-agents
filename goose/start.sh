#!/bin/bash

source /apps/infra/python/hanenv/bin/activate

pip install -r requirements.txt

set -a
source .env
set +a

python3 goose-bridge.py