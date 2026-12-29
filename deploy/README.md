# Aether hosted desktop

This image runs the native Aether shell, GTK applications and an Xvnc display on Alpine Linux. One deployment is one private desktop. All authenticated browser tabs share the same session. The login is aether. Supply a unique random password of at least 20 characters using the hosting provider's secret settings.

## Railway

Connect the repository branch to a Dockerfile service. Set AETHER_PASSWORD before deploying, mount a new volume at /home/aether and generate an HTTPS domain targeting port 3000. Railway supplies RAILWAY_PUBLIC_DOMAIN. For a custom domain set AETHER_HOST to the DNS name without a scheme, path or trailing slash. Use a single replica. Configure the provider to wait for GitHub checks and enable deployment failure notifications. The repository defines health and restart settings in railway.toml.

## VPS

Use a dedicated x86-64 Linux VM with Docker Compose, a DNS record and inbound TCP 80 and 443. Set AETHER_HOST and AETHER_PASSWORD in the deployment environment. Run `docker compose up --build -d --wait` from a verified checkout. Caddy handles TLS and forwards WebSockets. Verify `https://<hostname>/healthz`, then sign in at `/live/`. Check startup and recovery with `docker compose logs desktop`. Use an external HTTPS monitor for /healthz to detect host failures. Protect the host and block access from containers to private infrastructure and metadata endpoints.

## Operations

The container checks the display handshake and dock window. Three failed checks trigger a session restart. A failed restart terminates the service so the host can replace it. Unsaved work is lost on restart. The home volume retains files and preferences. Packages installed interactively outside the home volume are lost on container replacement. Take volume snapshots through the host before upgrades. For rollback, redeploy the last successful revision against its compatible volume. For an independent fallback, start the same revision on a second host with a fresh volume and a separate hostname, verify it and then change routing. Never mount a single writable home on multiple desktops.

The build runs a disposable session in a separate stage and requires application windows to appear. The GitHub workflow tests the final image after a display failure. Verify the hosted URL separately because provider routing, TLS and credentials are configured outside the image.
