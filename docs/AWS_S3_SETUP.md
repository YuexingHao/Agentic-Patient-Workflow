# AWS S3 Setup Guide

This guide will walk you through setting up an AWS account, creating S3 buckets, and configuring the data pipeline to use S3 for storage.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Step 1: Create an AWS Account](#step-1-create-an-aws-account)
3. [Step 2: Create IAM User and Access Keys](#step-2-create-iam-user-and-access-keys)
4. [Step 3: Create S3 Buckets](#step-3-create-s3-buckets)
5. [Step 4: Configure Bucket Permissions](#step-4-configure-bucket-permissions)
6. [Step 5: Configure Environment Variables](#step-5-configure-environment-variables)
7. [Step 6: Verify Setup](#step-6-verify-setup)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

- A valid email address
- A credit card (AWS offers a free tier, but requires a credit card for verification)
- Basic understanding of cloud storage concepts

---

## Step 1: Create an AWS Account

1. **Go to AWS Sign-up Page**
   - Visit [https://aws.amazon.com/](https://aws.amazon.com/)
   - Click "Create an AWS Account" or "Sign In to the Console"

2. **Complete Registration**
   - Enter your email address and choose a password
   - Provide your contact information
   - Verify your email address

3. **Payment Information**
   - Enter your credit card information (required for account verification)
   - Note: AWS Free Tier includes 5GB of S3 storage for 12 months

4. **Identity Verification**
   - AWS will call you to verify your phone number
   - Enter the verification code provided

5. **Select Support Plan**
   - Choose "Basic Plan" (free) for now
   - You can upgrade later if needed

6. **Sign In**
   - Once registration is complete, sign in to the AWS Management Console

---

## Step 2: Create IAM User and Access Keys

For security best practices, we'll create a dedicated IAM user with limited permissions instead of using your root account.

### 2.1 Create IAM User

1. **Navigate to IAM**
   - In the AWS Console, search for "IAM" in the search bar
   - Click on "IAM" service

2. **Create New User**
   - Click "Users" in the left sidebar
   - Click "Create user" button
   - Enter a username (e.g., `novitas-data-pipeline`)
   - Click "Next"

3. **Set Permissions**
   - Select "Attach policies directly"
   - Search for and select "AmazonS3FullAccess" (or create a custom policy with minimal permissions)
   - Click "Next"
   - Review and click "Create user"

### 2.2 Create Access Keys

1. **Select the User**
   - Click on the user you just created

2. **Create Access Key**
   - Go to the "Security credentials" tab
   - Scroll down to "Access keys" section
   - Click "Create access key"

3. **Choose Use Case**
   - Select "Application running outside AWS"
   - Check the confirmation box
   - Click "Next"

4. **Save Credentials**
   - **IMPORTANT**: Copy both the Access Key ID and Secret Access Key
   - Store them securely - you won't be able to see the secret key again
   - Click "Create access key"
   - Download the CSV file or copy the keys to a secure location

**Security Note**: Never commit these keys to version control. Always use environment variables.

---

## Step 3: Create S3 Buckets

You need to create two S3 buckets: one for raw data and one for processed data.

### 3.1 Create Raw Data Bucket

1. **Navigate to S3**
   - In the AWS Console, search for "S3"
   - Click on "S3" service

2. **Create Bucket**
   - Click "Create bucket" button
   - **Bucket name**: Enter a unique name (e.g., `novitas-data-raw-<your-username>`)
     - Note: S3 bucket names must be globally unique
     - Use lowercase letters, numbers, and hyphens only
   - **AWS Region**: Select your preferred region (e.g., `us-east-1`)
   - **Object Ownership**: Select "ACLs disabled (recommended)"
   - **Block Public Access**: Keep all settings enabled (recommended for security)
   - **Bucket Versioning**: Optional - enable if you want to track object versions
   - **Default encryption**: Enable "Server-side encryption with Amazon S3 managed keys (SSE-S3)"
   - Click "Create bucket"

### 3.2 Create Processed Data Bucket

1. **Create Second Bucket**
   - Click "Create bucket" again
   - **Bucket name**: Enter a unique name (e.g., `novitas-data-processed-<your-username>`)
   - Use the same settings as the raw bucket
   - Click "Create bucket"

### 3.3 Note Your Bucket Names

Write down both bucket names - you'll need them for configuration:
- Raw data bucket: `novitas-data-raw-<your-username>`
- Processed data bucket: `novitas-data-processed-<your-username>`

---

## Step 4: Configure Bucket Permissions

### 4.1 Verify IAM User Permissions

The IAM user you created should already have S3 permissions if you attached the `AmazonS3FullAccess` policy. If you want more restrictive permissions, you can create a custom policy:

1. **Create Custom Policy** (Optional)
   - Go to IAM → Policies
   - Click "Create policy"
   - Use the JSON editor and paste:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:PutObject",
                "s3:GetObject",
                "s3:DeleteObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::novitas-data-raw-*/*",
                "arn:aws:s3:::novitas-data-processed-*/*",
                "arn:aws:s3:::novitas-data-raw-*",
                "arn:aws:s3:::novitas-data-processed-*"
            ]
        }
    ]
}
```

2. **Attach Policy to User**
   - Go to IAM → Users
   - Select your user
   - Click "Add permissions" → "Attach policies directly"
   - Select your custom policy
   - Click "Add permissions"

---

## Step 5: Configure Environment Variables

### 5.1 Install AWS CLI (Optional but Recommended)

The AWS CLI can help verify your setup:

```bash
# macOS
brew install awscli

# Linux
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Windows
# Download and run the MSI installer from:
# https://awscli.amazonaws.com/AWSCLIV2.msi
```

### 5.2 Configure AWS Credentials

**Option A: Using AWS CLI (Recommended)**

```bash
aws configure
```

Enter the following when prompted:
- AWS Access Key ID: [Your Access Key ID]
- AWS Secret Access Key: [Your Secret Access Key]
- Default region name: [Your region, e.g., us-east-1]
- Default output format: json

**Option B: Using Environment Variables**

Create a `.env` file in your project root:

```bash
cp env.example .env
```

Edit `.env` and add your credentials:

```bash
# AWS Configuration
AWS_ACCESS_KEY_ID=your-access-key-id-here
AWS_SECRET_ACCESS_KEY=your-secret-access-key-here
AWS_REGION=us-east-1

# S3 Bucket Configuration
AWS_S3_RAW_BUCKET=novitas-data-raw-your-username
AWS_S3_PROCESSED_BUCKET=novitas-data-processed-your-username
```

**Important**: 
- Never commit the `.env` file to version control
- Add `.env` to your `.gitignore` file

### 5.3 Verify .gitignore

Make sure your `.gitignore` includes:

```
.env
*.env
```

---

## Step 6: Verify Setup

### 6.1 Test AWS Connection

You can test your AWS setup using Python:

```python
from utils.s3_storage import S3Storage

try:
    s3 = S3Storage()
    print("✅ S3 connection successful!")
    print(f"Raw bucket: {s3.raw_bucket}")
    print(f"Processed bucket: {s3.processed_bucket}")
except Exception as e:
    print(f"❌ Error: {e}")
```

### 6.2 Test Pipeline

Run a simple ingestion test:

```bash
# Make sure your .env file is configured
make ingest cat=symptom-data
```

If successful, you should see:
- Files uploaded to your S3 raw bucket
- Metadata created in your S3 processed bucket

### 6.3 Verify in AWS Console

1. Go to S3 in AWS Console
2. Check your raw bucket - you should see files under `symptom-data/raw/`
3. Check your processed bucket - you should see metadata under `symptom-data/metadata/`

---

## Troubleshooting

### Issue: "Access Denied" Error

**Solution:**
- Verify your IAM user has S3 permissions
- Check that bucket names in `.env` match your actual bucket names
- Ensure your access keys are correct

### Issue: "Bucket does not exist"

**Solution:**
- Verify bucket names are correct (case-sensitive)
- Check that buckets exist in the correct AWS region
- Ensure you're using the correct AWS account

### Issue: "No credentials found"

**Solution:**
- Check that `.env` file exists and has correct values
- Verify environment variables are loaded (check with `print(os.getenv("AWS_ACCESS_KEY_ID"))`)
- Try using `aws configure` to set up credentials

### Issue: "Invalid credentials"

**Solution:**
- Verify access key ID and secret access key are correct
- Check that IAM user is active
- Ensure access keys haven't been deleted or rotated

### Issue: "Region mismatch"

**Solution:**
- Ensure `AWS_REGION` in `.env` matches the region where your buckets were created
- Bucket names are globally unique, but buckets exist in specific regions

---

## Security Best Practices

1. **Never commit credentials**
   - Always use environment variables
   - Add `.env` to `.gitignore`

2. **Use IAM users, not root account**
   - Create dedicated IAM users with minimal required permissions
   - Rotate access keys regularly

3. **Enable MFA**
   - Enable Multi-Factor Authentication on your AWS account
   - Use MFA for IAM users when possible

4. **Monitor usage**
   - Set up AWS CloudWatch alarms for unusual activity
   - Review AWS Cost Explorer regularly

5. **Bucket policies**
   - Keep buckets private (Block Public Access enabled)
   - Use bucket policies for fine-grained access control

6. **Encryption**
   - Enable server-side encryption on buckets
   - Consider using AWS KMS for additional security

---

## Cost Estimation

### AWS Free Tier (First 12 Months)
- 5 GB of S3 storage
- 20,000 GET requests
- 2,000 PUT requests

### After Free Tier
- Storage: ~$0.023 per GB/month
- Requests: ~$0.0004 per 1,000 GET requests
- Data transfer: First 100 GB/month free, then ~$0.09 per GB

**Example Monthly Cost** (after free tier):
- 10 GB storage: ~$0.23
- 10,000 GET requests: ~$0.004
- 1,000 PUT requests: ~$0.005
- **Total: ~$0.24/month** (excluding data transfer)

---

## Next Steps

1. ✅ Verify your setup works with a test ingestion
2. ✅ Review your bucket structure in AWS Console
3. ✅ Set up AWS CloudWatch for monitoring (optional)
4. ✅ Configure lifecycle policies for old data (optional)
5. ✅ Set up backup/versioning if needed

---

## Additional Resources

- [AWS S3 Documentation](https://docs.aws.amazon.com/s3/)
- [IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [S3 Security Best Practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html)
- [AWS Free Tier](https://aws.amazon.com/free/)

---

## Support

If you encounter issues:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review AWS CloudWatch logs
3. Check AWS Service Health Dashboard
4. Contact AWS Support (if you have a support plan)

---

_Last updated: 2024_

