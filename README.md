# Slack Bot for Kubernetes Secret Management

A Slack bot that allows you to securely retrieve and view Kubernetes secrets directly from your Slack workspace. This bot provides a convenient way to access secrets without needing to use kubectl or access the Kubernetes cluster directly. It's particularly helpful for non-production environments where developers frequently test different configurations and need quick access to various secrets.

## Features

- 🔐 **Secure Secret Access**: Retrieve Kubernetes secrets using Slack slash commands
- 🎯 **Interactive UI**: Select specific secret keys through interactive Slack buttons
- 🔒 **Ephemeral Messages**: Secret values are sent as ephemeral messages (only visible to the user)
- 🏗️ **Kubernetes RBAC**: Uses proper Role-Based Access Control for secure secret access
- 📦 **Containerized**: Ready-to-deploy Docker container with proper resource limits
- 🚀 **Production Ready**: Includes health checks, logging, and error handling

## Prerequisites

- Kubernetes cluster (EKS, GKE, AKS, or any other)
- Slack workspace with admin permissions
- Docker registry access (for building and pushing the container image)

## Architecture

The bot consists of:
- **Slack Bot**: Handles slash commands and interactive messages
- **Kubernetes Client**: Connects to your cluster to read secrets
- **RBAC Configuration**: Service account with minimal required permissions
- **Docker Container**: Packaged application ready for deployment

## Setup Instructions

### 1. Create a Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps) and click "Create New App"
2. Choose "From scratch" and give your app a name
3. Select your workspace
4. Go to "OAuth & Permissions" and add these scopes:
   - `app_mentions:read`
   - `chat:write`
   - `commands`
   - `im:write`
   - `im:read`
5. Install the app to your workspace
6. Copy the **Bot User OAuth Token** and **App-Level Token** (for Socket Mode)

### 2. Configure Slash Command

1. In your Slack app settings, go to "Slash Commands"
2. Click "Create New Command"
3. Configure:
   - **Command**: `/get-secret`
   - **Request URL**: Leave empty (using Socket Mode)
   - **Short Description**: `Retrieve Kubernetes secrets`
   - **Usage Hint**: `<secret-name>`

### 3. Build and Push Docker Image

```bash
# Build the Docker image
docker build -t <docker-registry>/slack-bot-k8s-secret:latest .

# Push to your registry
docker push <docker-registry>/slack-bot-k8s-secret:latest
```

Replace `<docker-registry>` with your actual Docker registry URL (e.g., `your-registry.com` or `123456789.dkr.ecr.region.amazonaws.com`).

### 4. Deploy to Kubernetes

#### Create the Kubernetes Secret

```bash
kubectl create secret generic slack-bot-eks-secrets \
  --from-literal=SLACK_BOT_TOKEN="xoxb-your-bot-token" \
  --from-literal=SLACK_APP_TOKEN="xapp-your-app-token" \
  --namespace=default
```

#### Apply RBAC and Deployment

```bash
# Apply RBAC configuration
kubectl apply -f rbac.yml

# Apply the deployment
kubectl apply -f deployment.yml
```

### 5. Verify Deployment

```bash
# Check if the pod is running
kubectl get pods -l app=slack-bot-eks-secret

# Check logs
kubectl logs -l app=slack-bot-eks-secret
```

## Usage

### Basic Commands

1. **List available secrets** (if you have list permissions):
   ```
   /get-secret
   ```

2. **Get a specific secret**:
   ```
   /get-secret my-secret-name
   ```

3. **Select secret key**: The bot will show interactive buttons for each key in the secret. Click a button to see the decrypted value.

### Security Features

- **Ephemeral Messages**: Secret values are only visible to the user who requested them
- **Minimal Permissions**: The service account only has `get` and `list` permissions for secrets
- **Namespace Isolation**: Configured to work within a specific namespace (default: `default`)
- **No Persistent Storage**: No secret values are stored or logged

## Configuration

### Environment Variables

- `SLACK_BOT_TOKEN`: Your Slack bot token
- `SLACK_APP_TOKEN`: Your Slack app token (for Socket Mode)
- `K8S_NAMESPACE`: Kubernetes namespace to read secrets from (default: `default`)

### Customization

#### Change Namespace

To use a different namespace, update the `K8S_NAMESPACE` environment variable in `deployment.yml`:

```yaml
- name: K8S_NAMESPACE
  value: "your-namespace"
```

#### Modify Permissions

Edit `rbac.yml` to adjust the service account permissions:

```yaml
rules:
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get", "list"]  # Add or remove verbs as needed
```

## Troubleshooting

### Common Issues

1. **Bot not responding to commands**:
   - Check if the pod is running: `kubectl get pods -l app=slack-bot-eks-secret`
   - Verify Slack tokens are correct
   - Check logs: `kubectl logs -l app=slack-bot-eks-secret`

2. **Permission denied errors**:
   - Verify the service account has proper RBAC permissions
   - Check if the secret exists in the specified namespace
   - Ensure the service account is bound to the correct role

3. **Secret not found**:
   - Verify the secret name is correct
   - Check if the secret exists in the specified namespace
   - Ensure the namespace is correctly configured

### Logs

The bot provides detailed logging. Check logs with:

```bash
kubectl logs -l app=slack-bot-eks-secret -f
```

## Development

### Local Development

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set environment variables:
   ```bash
   export SLACK_BOT_TOKEN="your-bot-token"
   export SLACK_APP_TOKEN="your-app-token"
   export K8S_NAMESPACE="default"
   ```

3. Run locally:
   ```bash
   python retrieve-eks-secrets.py
   ```

### Project Structure

```
├── bot.py                    # Basic bot template (not used)
├── retrieve-eks-secrets.py   # Main bot application
├── deployment.yml            # Kubernetes deployment configuration
├── rbac.yml                 # RBAC configuration
├── Dockerfile               # Container configuration
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Security Considerations

- **Secret Access**: This bot provides access to Kubernetes secrets. Ensure proper RBAC is configured
- **Network Security**: Consider network policies to restrict pod communication
- **Token Security**: Store Slack tokens securely in Kubernetes secrets
- **Audit Logging**: Monitor secret access through Kubernetes audit logs
- **Regular Updates**: Keep the bot and dependencies updated for security patches

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is open source. Please ensure you comply with your organization's policies when using this tool.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review Kubernetes and Slack logs
3. Open an issue in this repository

---

**⚠️ Security Warning**: This bot provides access to sensitive Kubernetes secrets. Ensure proper access controls and monitoring are in place before deploying to production environments.