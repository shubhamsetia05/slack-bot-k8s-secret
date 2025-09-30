FROM python:3.9-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY retrieve-eks-secrets.py .

# Run the bot
CMD ["python", "retrieve-eks-secrets.py"] 