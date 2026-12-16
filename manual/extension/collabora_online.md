# Integrate Seafile with Collabora Online

## Set up Collabora Online

!!! tip "Deployment Tips"

    This guide installs Collabora Online as a separate container on the same Docker host as Seafile. **Make sure the host has sufficient CPU cores and RAM.**

    To install on another host, see [Collabora Online server on a standalone node](#collabora-online-server-on-a-standalone-node).

!!! note
    To integrate *Collabora Online* with Seafile, you have to enable **HTTPS** in your Seafile server:

    === "Deploy in Docker"

        Modify `.env` file:

        ```sh
        SEAFILE_SERVER_PROTOCOL=https
        ```

    === "Deploy from binary packages"

        Please follow the links to enable https by [Nginx](../setup_binary/https_with_nginx.md)


Download the `collabora.yml`

```sh
wget https://manual.seafile.com/14.0/repo/docker/collabora.yml
```

Insert `collabora.yml` to field `COMPOSE_FILE` lists (i.e., `COMPOSE_FILE='...,collabora.yml'`) and add the relative options in `.env`

```sh

COLLABORA_IMAGE=collabora/code:24.04.5.1.1 # Collabora Online image
COLLABORA_PORT=6232 # expose port
COLLABORA_USERNAME=<your Collabora Online admin username>
COLLABORA_PASSWORD=<your Collabora Online admin password>
COLLABORA_ENABLE_ADMIN_CONSOLE=true # enable admin console or not
COLLABORA_REMOTE_FONT= # remote font url
COLLABORA_ENABLE_FILE_LOGGING=false # use file logs or not, see FAQ
```

## Config Seafile

Add following config option to seahub_settings.py:


``` python
OFFICE_SERVER_TYPE = 'CollaboraOffice'
ENABLE_OFFICE_WEB_APP = True
OFFICE_WEB_APP_BASE_URL = 'http://collabora:9980/hosting/discovery'

# Expiration of WOPI access token
# WOPI access token is a string used by Seafile to determine the file's
# identity and permissions when viewing it with Collabora Online.
# And for security reason, this token should expire after a set time period
WOPI_ACCESS_TOKEN_EXPIRATION = 30 * 60   # seconds

# List of file formats to preview with Collabora Online.
# Only include extensions that your Collabora Online server supports.
OFFICE_WEB_APP_FILE_EXTENSION = ('odp', 'ods', 'odt', 'xls', 'xlsb', 'xlsm', 'xlsx','ppsx', 'ppt', 'pptm', 'pptx', 'doc', 'docm', 'docx')

# Enable editing files with Collabora Online
ENABLE_OFFICE_WEB_APP_EDIT = True

# List of file formats to edit with Collabora Online
OFFICE_WEB_APP_EDIT_FILE_EXTENSION = ('odp', 'ods', 'odt', 'xls', 'xlsb', 'xlsm', 'xlsx','ppsx', 'ppt', 'pptm', 'pptx', 'doc', 'docm', 'docx')
```

Then restart Seafile.

Open an office file in the Seafile web interface to see the preview rendered by Collabora Online. Here is an example:

![Collabora Online preview in Seafile](../images/libreoffice-online.png)

## Trouble shooting

Understanding how the integration work will help you debug the problem. When a user visits a file page:

1. (seahub->browser) Seahub will generate a page containing an iframe and send it to the browser
2. (browser->CollaboraOnline) With the iframe, the browser will try to load the file preview page from the CollaboraOnline
3. (CollaboraOnline->seahub) CollaboraOnline receives the request and sends a request to Seahub to get the file content
4. (CollaboraOnline->browser) CollaboraOnline sends the file preview page to the browser.

## FAQ

### About logs

CollaboraOnline container will output the logs in the stdout, you can use following command to access it

```sh
docker logs seafile-collabora
```

If you would like to use file to save log (i.e., a `.log` file), you can modify `.env` with following statment, and remove the notes in the `collabora.yml`

```sh
# .env
COLLABORA_ENABLE_FILE_LOGGING=True
COLLABORA_PATH=/opt/collabora # path of the collabora logs
```

```yml
# collabora.yml
# remove the following notes
...
services:
    collabora:
        ...
        volumes:
            - "${COLLABORA_PATH:-/opt/collabora}/logs:/opt/cool/logs/" # chmod 777 needed
        ...
...
```

Create the logs directory, and restart Seafile server

```sh
mkdir -p /opt/collabora
chmod 777 /opt/collabora
docker compose down
docker compose up -d
```

### Collabora Online server on a standalone node

!!! note
    To deploy Collabora Online on a standalone node, follow the [official Collabora documentation](https://sdk.collaboraonline.com/docs/installation/CODE_Docker_image.html#code-docker-image) instead of using the `collabora.yml` provided by Seafile.

    The CollaboraOnline must be configured to use HTTPS on the standard port (443), and requests should be reverse-proxied to Collabora’s port 9980.

After a successful deployment, you only need to specify the values of the following fields in `seahub_settings.py` and then restart the service.
```py
OFFICE_SERVER_TYPE = 'CollaboraOffice'
ENABLE_OFFICE_WEB_APP = True
OFFICE_WEB_APP_BASE_URL = 'https://<Your CollaboraOnline host url>/hosting/discovery'
WOPI_ACCESS_TOKEN_EXPIRATION = 30 * 60
ENABLE_OFFICE_WEB_APP_EDIT = True
```
