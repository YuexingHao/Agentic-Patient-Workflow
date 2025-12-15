# OpenAI Setup Guide for Novitas Data Processing Pipeline

This guide provides detailed instructions for setting up OpenAI API access for the Novitas AI-powered data extraction pipeline. OpenAI GPT-4 is used to extract and classify medical data from uploaded files.

## Table of Contents

1. [Overview](#overview)
2. [Creating an OpenAI Account](#creating-an-openai-account)
3. [Getting Your API Key](#getting-your-api-key)
4. [Setting Up Billing](#setting-up-billing)
5. [Configuring the Application](#configuring-the-application)
6. [Testing the Setup](#testing-the-setup)
7. [Cost Management](#cost-management)
8. [Troubleshooting](#troubleshooting)
9. [Security Best Practices](#security-best-practices)
10. [Alternative AI Providers](#alternative-ai-providers)

---

## Overview

The Novitas pipeline uses OpenAI's GPT-4 model to:
- Extract individual data items from medical files
- Classify each item according to MEDICAL_DATA_CLASSIFICATIONS.md
- Structure data according to MongoDB schemas
- Handle various file formats (PDF, JSON, CSV, TXT, DOCX)

**Recommended Model:** GPT-4 (best accuracy for medical data extraction)
**Alternative Models:** GPT-4 Turbo (faster, lower cost), GPT-3.5 Turbo (cheaper, less accurate)

---

## Creating an OpenAI Account

### Step 1: Sign Up

1. Go to https://platform.openai.com/signup
2. Click "Sign up" or "Get started"
3. Choose your sign-up method:
   - **Email**: Enter your email address and create a password
   - **Google**: Sign up with your Google account
   - **Microsoft**: Sign up with your Microsoft account

4. Verify your email address (check your inbox for verification link)
5. Complete any additional verification steps

### Step 2: Complete Profile

1. After signing up, you'll be prompted to complete your profile
2. Provide your name and organization (optional)
3. Accept the terms of service and usage policies

### Step 3: Verify Phone Number

1. OpenAI requires phone verification for security
2. Enter your phone number
3. Enter the verification code sent via SMS
4. Complete the verification process

---

## Getting Your API Key

### Step 1: Navigate to API Keys

1. Log in to https://platform.openai.com
2. Click on your profile icon (top right)
3. Select "API keys" from the dropdown menu
   - Or go directly to: https://platform.openai.com/api-keys

### Step 2: Create a New API Key

1. Click "Create new secret key"
2. Give your key a name (e.g., "Novitas Data Pipeline")
3. **Important**: Copy the API key immediately
   - The key will only be shown once
   - Format: `sk-...` (starts with "sk-")
   - Example: `sk-proj-abc123xyz789...`

4. **Save the key securely** - you won't be able to see it again!

### Step 3: Secure Your API Key

**⚠️ Security Warning:**
- Never commit API keys to version control
- Never share API keys publicly
- Treat API keys like passwords

**Best Practices:**
- Store in environment variables (`.env` file)
- Use secret management tools in production
- Rotate keys periodically
- Use different keys for development and production

---

## Setting Up Billing

OpenAI API usage is pay-as-you-go. You need to add a payment method to use the API.

### Step 1: Add Payment Method

1. Go to https://platform.openai.com/account/billing
2. Click "Add payment method"
3. Enter your payment details:
   - Credit card or debit card
   - Billing address
4. Click "Save"

### Step 2: Set Usage Limits (Recommended)

1. In the billing section, find "Usage limits"
2. Set a **hard limit** to prevent unexpected charges:
   - Recommended: $50-100/month for development
   - Adjust based on your needs
3. Set up **billing alerts**:
   - Get notified at 50%, 75%, 90% of your limit
   - Helps prevent surprise bills

### Step 3: Understand Pricing

**GPT-4 Pricing (as of 2024):**
- **Input**: ~$0.03 per 1K tokens
- **Output**: ~$0.06 per 1K tokens

**GPT-4 Turbo Pricing:**
- **Input**: ~$0.01 per 1K tokens
- **Output**: ~$0.03 per 1K tokens

**GPT-3.5 Turbo Pricing:**
- **Input**: ~$0.0005 per 1K tokens
- **Output**: ~$0.0015 per 1K tokens

**Token Estimation:**
- 1 token ≈ 4 characters
- 1,000 tokens ≈ 750 words
- Average medical file: 2,000-10,000 tokens

**Example Costs:**
- Processing 100 files/month (avg 5K tokens each):
  - GPT-4: ~$45/month
  - GPT-4 Turbo: ~$20/month
  - GPT-3.5 Turbo: ~$3/month

---

## Configuring the Application

### Step 1: Install Dependencies

```bash
# Install all dependencies (includes openai package)
make install

# Or install just data dependencies
make install-data
```

### Step 2: Update Environment Variables

1. Copy `env.example` to `.env`:
   ```bash
   cp env.example .env
   ```

2. Edit `.env` and add your OpenAI configuration:

   ```bash
   # OpenAI Configuration
   OPENAI_API_KEY=sk-proj-your-actual-api-key-here
   AI_MODEL=gpt-4  # or gpt-4-turbo, gpt-3.5-turbo
   ```

3. **Important**: Never commit `.env` to version control!

### Step 3: Verify Configuration

The application will automatically use these environment variables when initializing the AI extractor.

---

## Testing the Setup

### Option 1: Using Python Script

Create a test script `test_openai.py`:

```python
#!/usr/bin/env python3
"""Test OpenAI connection and extraction."""

import os
from dotenv import load_dotenv
from utils.ai_extractor import AIExtractor

# Load environment variables
load_dotenv()

try:
    # Initialize AI extractor
    extractor = AIExtractor()
    
    print("✅ Successfully initialized OpenAI client!")
    print(f"Model: {extractor.model}")
    
    # Test with sample content
    sample_content = """
    ICD-10 Code: E11.9
    Description: Type 2 diabetes mellitus without complications
    """
    
    result = extractor.extract_data_items(
        file_content=sample_content,
        upload_category="medical-dictionaries",
        filename="test.txt"
    )
    
    print(f"✅ Extraction successful!")
    print(f"Extracted {len(result)} data items")
    print(f"First item: {result[0] if result else 'None'}")
    
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nTroubleshooting:")
    print("1. Check your OPENAI_API_KEY in .env")
    print("2. Verify your API key is valid")
    print("3. Check your billing/payment method")
    print("4. Ensure you have API access enabled")
```

Run it:

```bash
python test_openai.py
```

### Option 2: Test via Web Interface

1. Start the web server:
   ```bash
   make web
   ```

2. Upload a test file via the web interface
3. Click "Process" button
4. Check the response for success/error messages
5. Check MongoDB for stored documents

### Option 3: Check API Usage

1. Go to https://platform.openai.com/usage
2. View your API usage and costs
3. Monitor token consumption

---

## Cost Management

### Strategies to Reduce Costs

1. **Use GPT-4 Turbo instead of GPT-4:**
   - 3x cheaper
   - Still very accurate
   - Faster responses

2. **Use GPT-3.5 Turbo for simple extractions:**
   - 20x cheaper than GPT-4
   - Good for structured data
   - Less accurate for complex medical data

3. **Chunk Large Files:**
   - Process files in smaller chunks
   - Reduces token usage
   - Already implemented in the pipeline

4. **Set Usage Limits:**
   - Hard limits prevent overages
   - Billing alerts notify you early

5. **Cache Results:**
   - Don't reprocess the same file
   - Store processing status

### Monitoring Usage

1. **Dashboard**: https://platform.openai.com/usage
   - Real-time usage tracking
   - Cost breakdown by model
   - Daily/monthly summaries

2. **Set Up Alerts:**
   - Email notifications at usage thresholds
   - SMS alerts for high usage

3. **Review Regularly:**
   - Check weekly for unexpected usage
   - Adjust limits as needed

---

## Troubleshooting

### API Key Not Working

**Error:** `Invalid API key provided`

**Solutions:**
1. Verify API key is correct (starts with `sk-`)
2. Check for extra spaces or newlines in `.env`
3. Ensure key hasn't been revoked
4. Try creating a new API key

### Rate Limit Errors

**Error:** `Rate limit exceeded`

**Solutions:**
1. Wait a few minutes and retry
2. Implement exponential backoff (already in code)
3. Reduce concurrent requests
4. Upgrade to higher tier if needed

### Billing Issues

**Error:** `Insufficient credits` or `Payment method required`

**Solutions:**
1. Add/update payment method
2. Check billing status: https://platform.openai.com/account/billing
3. Ensure payment method is valid
4. Check for any payment failures

### Model Not Available

**Error:** `Model not found` or `Model access denied`

**Solutions:**
1. Verify model name is correct: `gpt-4`, `gpt-4-turbo`, `gpt-3.5-turbo`
2. Check if you have access to the model
3. Some models require approval (GPT-4 may require waitlist)
4. Try GPT-3.5 Turbo as fallback

### Timeout Errors

**Error:** `Request timeout` or `Connection timeout`

**Solutions:**
1. Check internet connection
2. Increase timeout settings (if configurable)
3. Retry the request
4. Check OpenAI status: https://status.openai.com

### Invalid JSON Response

**Error:** `Failed to parse AI response as JSON`

**Solutions:**
1. This is handled automatically with retries
2. Check OpenAI API status
3. Verify prompt template is correct
4. Model may be returning malformed JSON (rare)

---

## Security Best Practices

### 1. Protect Your API Key

```bash
# ✅ DO: Store in .env file
OPENAI_API_KEY=sk-proj-...

# ❌ DON'T: Commit to git
# ❌ DON'T: Hardcode in source files
# ❌ DON'T: Share in chat/email
```

### 2. Use Environment Variables

```python
# ✅ DO: Load from environment
api_key = os.getenv("OPENAI_API_KEY")

# ❌ DON'T: Hardcode
api_key = "sk-proj-abc123..."  # NEVER DO THIS
```

### 3. Rotate Keys Regularly

- Create new keys every 3-6 months
- Revoke old keys after creating new ones
- Update `.env` file with new key

### 4. Monitor Usage

- Check usage dashboard regularly
- Set up billing alerts
- Review unexpected spikes in usage

### 5. Use Different Keys for Environments

- Development key for local testing
- Production key for live system
- Staging key for testing environment

### 6. Implement Access Controls

- Limit who can access API keys
- Use secret management tools (AWS Secrets Manager, HashiCorp Vault)
- Audit key usage

---

## Alternative AI Providers

If you prefer not to use OpenAI, the system can be adapted for other providers:

### Anthropic Claude

**Setup:**
1. Sign up at https://www.anthropic.com
2. Get API key from https://console.anthropic.com
3. Install: `pip install anthropic`
4. Update `utils/ai_extractor.py` to use Claude API

**Advantages:**
- Excellent for medical data
- Good safety features
- Competitive pricing

### Local LLMs

**Options:**
- Ollama (easy setup)
- Llama 2/3 (open source)
- Mistral (open source)

**Advantages:**
- No API costs
- Data privacy
- Full control

**Disadvantages:**
- Requires powerful hardware
- Lower accuracy than GPT-4
- More setup complexity

---

## Quick Reference

### Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-proj-your-key-here

# Optional (defaults shown)
AI_MODEL=gpt-4  # or gpt-4-turbo, gpt-3.5-turbo
```

### Common Commands

```bash
# Test OpenAI connection
python test_openai.py

# Process a file via web interface
# Upload file → Click "Process" button

# Check API usage
# Visit: https://platform.openai.com/usage
```

### API Endpoints

- **Dashboard**: https://platform.openai.com
- **API Keys**: https://platform.openai.com/api-keys
- **Usage**: https://platform.openai.com/usage
- **Billing**: https://platform.openai.com/account/billing
- **Documentation**: https://platform.openai.com/docs

### Support Resources

- **OpenAI Help Center**: https://help.openai.com
- **API Documentation**: https://platform.openai.com/docs
- **Community Forum**: https://community.openai.com
- **Status Page**: https://status.openai.com

---

## Next Steps

After setting up OpenAI:

1. **Test Connection:**
   - Run test script
   - Verify API key works

2. **Configure Application:**
   - Update `.env` with API key
   - Choose appropriate model

3. **Set Usage Limits:**
   - Add payment method
   - Set hard limits
   - Configure alerts

4. **Test Processing:**
   - Upload a test file
   - Process it via web interface
   - Verify data in MongoDB

5. **Monitor Usage:**
   - Check usage dashboard regularly
   - Adjust limits as needed
   - Optimize costs

---

**Last Updated:** 2024-01-XX  
**Version:** 1.0
