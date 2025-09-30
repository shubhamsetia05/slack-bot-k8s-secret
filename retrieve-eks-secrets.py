from kubernetes import client, config
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
import os
import base64
import logging
import sys
from datetime import datetime
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Initialize the Slack app with tokens from environment variables
try:
    app = App(token=os.environ["SLACK_BOT_TOKEN"])
    logger.info("Slack app initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Slack app: {e}")
    raise

# Get namespace from environment variable or use default
NAMESPACE = os.getenv('K8S_NAMESPACE', 'default')
logger.info(f"Using namespace: {NAMESPACE}")

def get_k8s_client():
    """Initialize Kubernetes client using in-cluster config"""
    try:
        config.load_incluster_config()
        logger.info("Successfully loaded in-cluster config")
        return client.CoreV1Api()
    except config.ConfigException as e:
        logger.warning(f"Failed to load in-cluster config: {e}")
        logger.info("Falling back to kubeconfig")
        config.load_kube_config()
        return client.CoreV1Api()

def send_message(slack_client, channel_id, user_id, text=None, blocks=None):
    """Helper function to send messages that works in both DM and channels"""
    try:
        logger.info(f"Attempting to send message to channel {channel_id} for user {user_id}")
        
        # For DMs, we need to open a conversation first
        if channel_id.startswith('D'):  # DM channels start with 'D'
            logger.info("Opening DM conversation")
            response = slack_client.conversations_open(users=[user_id])
            dm_channel_id = response['channel']['id']
            logger.info(f"DM channel opened: {dm_channel_id}")
            
            if blocks:
                slack_client.chat_postMessage(channel=dm_channel_id, blocks=blocks)
            else:
                slack_client.chat_postMessage(channel=dm_channel_id, text=text)
        else:
            # For regular channels
            logger.info("Sending message to regular channel")
            if blocks:
                slack_client.chat_postMessage(channel=channel_id, blocks=blocks)
            else:
                slack_client.chat_postMessage(channel=channel_id, text=text)
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        # Fallback to DM if channel posting fails
        try:
            logger.info("Attempting DM fallback")
            response = slack_client.conversations_open(users=[user_id])
            dm_channel_id = response['channel']['id']
            if blocks:
                slack_client.chat_postMessage(channel=dm_channel_id, blocks=blocks)
            else:
                slack_client.chat_postMessage(channel=dm_channel_id, text=text)
        except Exception as dm_error:
            logger.error(f"Error sending DM: {dm_error}")

@app.command("/get-secret")
def handle_secret_command(ack, command, client):
    """Handle the slash command to get secret"""
    try:
        logger.info(f"Received command: {command}")
        ack()
        
        channel_id = command.get('channel_id')
        user_id = command.get('user_id')
        secret_name = command['text'].strip()
        
        logger.info(f"Processing command for secret {secret_name} in channel {channel_id} by user {user_id}")
        
        if not secret_name:
            send_message(
                client,
                channel_id,
                user_id,
                text="Please provide a secret name. Usage: /get-secret <secret-name>"
            )
            return

        try:
            k8s_client = get_k8s_client()
            logger.info(f"Attempting to read secret {secret_name} from namespace {NAMESPACE}")
            secret = k8s_client.read_namespaced_secret(secret_name, NAMESPACE)
            
            secret_keys = list(secret.data.keys()) if secret.data else []
            logger.info(f"Found {len(secret_keys)} keys in secret")
            
            if not secret_keys:
                send_message(
                    client,
                    channel_id,
                    user_id,
                    text=f"No keys found in secret '{secret_name}'"
                )
                return

            blocks = [
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"Select a key from secret *{secret_name}*:"}
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": key},
                            "value": f"{secret_name}:{key}",
                            "action_id": f"show_secret_value_{key}"
                        } for key in secret_keys
                    ]
                }
            ]
            
            # Add a text fallback for accessibility
            text_fallback = f"Select a key from secret {secret_name}:\n" + "\n".join([f"- {key}" for key in secret_keys])
            send_message(client, channel_id, user_id, text=text_fallback, blocks=blocks)

        except client.kubernetes.client.exceptions.ApiException as e:
            error_message = ""
            if e.status == 404:
                error_message = f"Secret '{secret_name}' not found in namespace '{NAMESPACE}'"
            elif e.status == 403:
                error_message = f"Access denied. Please check permissions for namespace '{NAMESPACE}'. Error: {e.body}"
            else:
                error_message = f"Error accessing secret: {str(e)}"
            
            logger.error(f"Kubernetes API error: {error_message}")
            send_message(client, channel_id, user_id, text=error_message)
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            send_message(
                client,
                channel_id,
                user_id,
                text=f"An error occurred: {str(e)}"
            )
    except Exception as e:
        logger.error(f"Error in handle_secret_command: {e}")
        try:
            send_message(
                client,
                channel_id,
                user_id,
                text=f"An unexpected error occurred: {str(e)}"
            )
        except:
            logger.error("Failed to send error message to user")

@app.action(re.compile("^show_secret_value_"))
def handle_show_secret(ack, body, client):
    """Handle the button click to show secret value"""
    try:
        logger.info(f"Received button click: {body}")
        ack()
        
        secret_name, key = body["actions"][0]["value"].split(":")
        channel_id = body["channel"]["id"]
        user_id = body["user"]["id"]
        
        logger.info(f"Processing secret value request for {secret_name}:{key}")
        
        k8s_client = get_k8s_client()
        secret = k8s_client.read_namespaced_secret(secret_name, NAMESPACE)
        secret_value = base64.b64decode(secret.data[key]).decode()
        
        # Always send secret values as ephemeral messages
        client.chat_postEphemeral(
            channel=channel_id,
            user=user_id,
            text=f"Value for *{key}* in secret *{secret_name}*:\n```{secret_value}```"
        )
        
    except Exception as e:
        logger.error(f"Error showing secret value: {e}")
        try:
            client.chat_postEphemeral(
                channel=body["channel"]["id"],
                user=body["user"]["id"],
                text=f"Error retrieving secret value: {str(e)}"
            )
        except:
            logger.error("Failed to send error message to user")

if __name__ == "__main__":
    try:
        logger.info("Starting Slack bot...")
        handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
        handler.start()
    except Exception as e:
        logger.error(f"Failed to start Slack bot: {e}")
        sys.exit(1) 