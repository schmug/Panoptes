# Cloudflare Tunnel Setup

This guide explains how to configure Cloudflare Tunnel (cloudflared) for secure remote access to ARTEMIS with authentication.

## Overview

Cloudflare Tunnel creates a secure, outbound-only connection between your ARTEMIS deployment and Cloudflare's network. This allows you to:

- Access the API and dashboard remotely without exposing ports
- Add authentication via Cloudflare Access policies
- Get automatic HTTPS with valid certificates
- Protect against DDoS and other attacks

## Prerequisites

- A Cloudflare account (free tier works)
- A domain added to Cloudflare (for public hostnames)
- Docker and Docker Compose installed

## Setup Steps

### 1. Create a Cloudflare Tunnel

1. Log in to the [Cloudflare Zero Trust Dashboard](https://one.dash.cloudflare.com/)
2. Navigate to **Networks** > **Tunnels**
3. Click **Create a tunnel**
4. Select **Cloudflared** as the connector type
5. Name your tunnel (e.g., `artemis-tunnel`)
6. Copy the tunnel token shown - you'll need this for the next step

### 2. Configure Environment

Add your tunnel token to your `.env` file:

```bash
CLOUDFLARE_TUNNEL_TOKEN=your-tunnel-token-here
```

### 3. Configure Public Hostnames

In the Cloudflare Zero Trust dashboard, configure public hostnames for your tunnel:

#### API Service
- **Subdomain**: `api` (or your preference)
- **Domain**: Select your domain
- **Service**: `http://api:8000`

#### Dashboard Service
- **Subdomain**: `dashboard` (or your preference)
- **Domain**: Select your domain
- **Service**: `http://dashboard:80`

### 4. Add Authentication (Recommended)

To protect your ARTEMIS deployment with authentication:

1. In Zero Trust Dashboard, go to **Access** > **Applications**
2. Click **Add an application** > **Self-hosted**
3. Configure:
   - **Application name**: ARTEMIS Dashboard
   - **Session duration**: Choose your preference
   - **Application domain**: Your dashboard hostname (e.g., `dashboard.yourdomain.com`)
4. Add an access policy:
   - **Policy name**: Allowed Users
   - **Action**: Allow
   - **Include**: Configure who can access (email, email domain, identity provider, etc.)
5. Repeat for the API if needed

### 5. Start Services

Launch ARTEMIS with the tunnel configuration:

```bash
# Start all services including the tunnel
docker compose -f docker-compose.yml -f docker-compose.tunnel.yml up -d

# View logs
docker compose -f docker-compose.yml -f docker-compose.tunnel.yml logs -f cloudflared

# Stop services
docker compose -f docker-compose.yml -f docker-compose.tunnel.yml down
```

## Verification

1. Check that the tunnel is connected:
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.tunnel.yml logs cloudflared
   ```
   Look for: `Connection registered` or `Tunnel is connected`

2. In the Cloudflare dashboard, verify the tunnel shows as **Healthy**

3. Access your services via the configured hostnames:
   - Dashboard: `https://dashboard.yourdomain.com`
   - API: `https://api.yourdomain.com`

## Troubleshooting

### Tunnel not connecting

- Verify `CLOUDFLARE_TUNNEL_TOKEN` is set correctly in `.env`
- Check cloudflared logs: `docker compose -f docker-compose.yml -f docker-compose.tunnel.yml logs cloudflared`
- Ensure the tunnel exists in Cloudflare dashboard

### Services unreachable

- Verify public hostname configuration points to correct internal services
- Check that api and dashboard containers are running and healthy
- Ensure service names match docker-compose service names (`api`, `dashboard`)

### Authentication issues

- Verify Access policies are correctly configured
- Check that your identity provider is properly set up
- Review Access logs in Zero Trust dashboard

## Security Considerations

- The tunnel token grants access to route traffic through your tunnel - keep it secret
- Use Access policies to restrict who can reach your services
- Consider enabling additional security features like device posture checks
- Regularly rotate tunnel tokens if compromised

## Architecture

```
Internet → Cloudflare Edge → Cloudflare Tunnel → cloudflared container
                                                        ↓
                                              artemis-network
                                                   ↓     ↓
                                                 api   dashboard
```

All traffic flows through Cloudflare's network, providing:
- DDoS protection
- Web Application Firewall (WAF)
- Bot management
- Access control via Zero Trust policies
