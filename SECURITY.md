# 🔒 Security Guide for Extended Trading Bot

## Why Security Matters

Your API keys give **full access** to your trading account. If someone gets them, they can:
- Place trades on your behalf
- Withdraw your funds
- Access your account information
- Cause financial losses

**Treat your keys like your bank account password!**

## ✅ Quick Security Checklist

- [ ] Created `.env` file from template
- [ ] Added `.env` to `.gitignore`
- [ ] Never committed `.env` to Git
- [ ] Never shared keys in Discord/Telegram
- [ ] Using separate API keys for testing
- [ ] Regularly checking for unauthorized access
- [ ] Running bot on secure, private computer

## 📁 Using .env Files (RECOMMENDED)

### Why .env Files Are Better

❌ **NEVER do this:**
```python
API_KEY = "sk_live_abc123xyz789"  # Visible in code!
```

✅ **DO this instead:**
```python
API_KEY = os.getenv("EXTENDED_API_KEY")  # Loaded from .env
```

### Setting Up Your .env File

**Step 1: Copy the template**
```bash
# On Mac/Linux
cp .env.template .env

# On Windows
copy .env.template .env
```

**Step 2: Edit .env with your credentials**
```bash
# Use any text editor
notepad .env          # Windows
nano .env             # Linux
open -e .env          # Mac
```

**Step 3: Add your real credentials**
```bash
EXTENDED_API_KEY=your_actual_api_key_here
EXTENDED_PUBLIC_KEY=your_actual_public_key_here
EXTENDED_PRIVATE_KEY=your_actual_private_key_here
EXTENDED_VAULT_ID=12345
```

**Step 4: Verify .env is in .gitignore**
```bash
# Check that .gitignore contains:
.env
.env.local
.env.*.local
```

## 🚫 What NEVER to Do

### 1. Never Commit Credentials to Git
```bash
# ALWAYS check before committing:
git status

# If you see .env listed, DON'T commit!
# Add it to .gitignore immediately
```

### 2. Never Share Keys Publicly
❌ Discord messages
❌ Telegram groups
❌ GitHub issues
❌ Screenshots with visible keys
❌ Pasting in forums
❌ Email (unless encrypted)

### 3. Never Hardcode Credentials
```python
# ❌ WRONG - Keys visible in code
API_KEY = "sk_live_abc123"

# ✅ CORRECT - Keys in .env file
API_KEY = os.getenv("EXTENDED_API_KEY")
```

### 4. Never Use Production Keys for Testing
- Create separate API keys for testnet
- Create separate API keys for mainnet
- Label them clearly in Extended dashboard

## 🛡️ Layered Security Approach

### Layer 1: File Permissions
Make your .env file readable only by you:

**On Mac/Linux:**
```bash
chmod 600 .env
```

**On Windows:**
1. Right-click .env
2. Properties → Security → Advanced
3. Remove all users except yourself
4. Set to Read-only

### Layer 2: Environment Isolation
Use virtual environments to isolate your bot:

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Mac/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Layer 3: System Security
- Use strong password for your computer
- Enable disk encryption (BitLocker/FileVault)
- Keep antivirus updated
- Don't run bot on shared/public computers

### Layer 4: Network Security
- Use secure WiFi (not public)
- Consider using a VPN
- Enable firewall
- Monitor for suspicious connections

## 🔑 API Key Management

### Creating Separate Keys

**For Testnet:**
1. Go to testnet.extended.exchange
2. Create API key labeled "Bot - Testnet"
3. Save to a separate .env.testnet file

**For Mainnet:**
1. Go to app.extended.exchange
2. Create API key labeled "Bot - Mainnet"
3. Save to .env file
4. Set strict permissions

### Key Rotation
Regularly rotate your API keys:

```bash
# Every 30-90 days:
1. Create new API key on Extended
2. Update .env file
3. Test with new key
4. Delete old key from Extended
```

### Key Revocation
If you suspect compromise:

1. **IMMEDIATELY** revoke key on Extended dashboard
2. Create new key
3. Update .env file
4. Check for unauthorized trades
5. Consider withdrawing funds temporarily

## 📂 File Structure for Security

```
your-bot-folder/
├── .env                    # YOUR SECRETS (never commit!)
├── .env.template          # Template (safe to commit)
├── .gitignore             # Protects sensitive files
├── extended_trading_bot.py
├── requirements.txt
└── logs/
    └── extended_bot.log   # May contain sensitive info
```

**.gitignore should include:**
```
.env
.env.*
*.log
logs/
config.py
```

## 🔍 Checking for Exposed Secrets

### Before Committing to Git
```bash
# Check what will be committed
git status
git diff

# NEVER see .env in the output!
```

### If You Accidentally Committed Secrets

**Act fast!**

1. **Revoke the keys immediately** on Extended
2. Remove from Git history:
```bash
# Remove file from Git
git rm --cached .env
git commit -m "Remove .env file"

# To completely remove from history (advanced):
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch .env" \
  --prune-empty --tag-name-filter cat -- --all
```

3. **Force push** (if already pushed):
```bash
git push origin --force --all
```

4. Create new API keys
5. Never use old keys again

## 🎯 Best Practices Summary

### DO ✅
- Use `.env` files for all secrets
- Keep `.env` in `.gitignore`
- Use separate keys for test/production
- Rotate keys regularly (30-90 days)
- Set restrictive file permissions
- Use virtual environments
- Monitor for suspicious activity
- Run on secure, private machines

### DON'T ❌
- Hardcode credentials in code
- Commit `.env` to Git
- Share keys publicly
- Use same keys for test/prod
- Run on shared computers
- Use public WiFi without VPN
- Leave keys in screenshots
- Store keys in cloud notes

## 🚨 Signs of Compromise

Watch for these warning signs:

1. **Unexpected trades** in your account
2. **Unusual API usage** in Extended dashboard
3. **Balance changes** you didn't make
4. **Failed login attempts** notifications
5. **API errors** about invalid signatures

**If you see any of these:**
1. Revoke API keys immediately
2. Change your Extended password
3. Check transaction history
4. Contact Extended support
5. Review your computer for malware

## 🔐 Advanced Security

### Using Environment Variable Encryption

For extra security, encrypt your .env file:

```bash
# Install encryption tool
pip install cryptography

# Encrypt .env (creates .env.enc)
python encrypt_env.py encrypt

# Decrypt when needed
python encrypt_env.py decrypt
```

### Using Secret Management Services

For production deployments:

- **AWS Secrets Manager**
- **HashiCorp Vault**
- **Azure Key Vault**
- **Google Secret Manager**

### Hardware Security Keys

Consider using:
- YubiKey for 2FA
- Hardware wallet for ultimate security
- Encrypted USB drives for backups

## 📝 Security Audit Checklist

Run this monthly:

```bash
# 1. Check .gitignore
cat .gitignore | grep .env

# 2. Verify .env permissions
ls -la .env

# 3. Check for exposed keys in Git
git log --all --full-history -- .env

# 4. Review API key usage on Extended
# (Check dashboard)

# 5. Rotate API keys if needed
# (Every 30-90 days)

# 6. Check for unauthorized trades
# (Review trading history)
```

## 🆘 Emergency Response Plan

### If Keys Are Compromised

**Within 5 minutes:**
1. Revoke API keys on Extended dashboard
2. Cancel all open orders
3. Close all positions (if suspicious activity)

**Within 30 minutes:**
4. Change Extended account password
5. Enable 2FA if not already enabled
6. Review transaction history
7. Create new API keys

**Within 24 hours:**
8. Scan computer for malware
9. Review all code for vulnerabilities
10. Update all passwords
11. Contact Extended support

### If Computer Is Compromised
1. Disconnect from internet
2. Revoke all API keys from another device
3. Run antivirus scan
4. Consider reformatting computer
5. Never use old keys again

## 📚 Additional Resources

- **Extended Security Docs**: https://docs.extended.exchange/
- **OWASP Security Guide**: https://owasp.org/
- **Python Security**: https://python.readthedocs.io/en/stable/library/security.html
- **Git Security**: https://git-scm.com/book/en/v2/Git-Tools-Credential-Storage

## 💡 Security Tips by Experience Level

### Beginner
1. Use .env files (never hardcode)
2. Add .env to .gitignore
3. Use testnet first
4. Run on personal computer only

### Intermediate
5. Set file permissions (chmod 600)
6. Use virtual environments
7. Rotate keys monthly
8. Monitor API usage

### Advanced
9. Use secret management service
10. Implement key encryption
11. Set up automated monitoring
12. Use hardware security keys

---

**Remember: Security is not optional!**

Your API keys are as valuable as your wallet private keys. Treat them with the same level of care.

If you're ever unsure about security, err on the side of caution:
- Don't share it
- Don't commit it
- Don't expose it

**When in doubt, create new keys and start fresh!**
