#!/bin/bash

# Stop running containers
docker compose down

# Rebuild and start in detached mode
docker compose up -d --build

docker logs -f backend-app