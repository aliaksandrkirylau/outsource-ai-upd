# shellcheck shell=bash
# What the deploy has to know about this project. Read by deploy.sh here and by server.sh on the server.
# Only assignments: this text is also sent through "bash -s" in front of server.sh. No secrets.

APP_TITLE="My app"                 # the name in the messages
RELEASE_FILES=(Dockerfile .dockerignore compose.prod.yml compose.proxy.yml deploy src) # what goes to the server, all of it in git
APP_INNER_PORT=8000                # the port inside the container
APP_UID=10001                      # the user of the container, the owner of /data (Dockerfile)
HEALTH_PATH=/health                # answers without a sign-in, and reads the database
HEALTH_TEXT='"status":"ok"'        # what stands in its good answer
REQUIRED_SETTINGS=""               # names that must be filled in config/.env on the server: "APP_PASSWORD API_TOKEN"
DATABASE_FILE=""                   # the SQLite file below /data, "app.db"; empty: nothing to copy
BACKUP_IMAGE=""                    # empty: the image of the app has Python; otherwise python:3.13-slim
