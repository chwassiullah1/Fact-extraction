# Deployment Guide - AI03 Fact Extraction System

## Quick Deployment Options

### Option 1: Deploy to Render (Recommended - Free Tier)

1. **Prerequisites:**
   - GitHub account
   - Render account (free): https://render.com

2. **Steps:**
   ```bash
   # Push your code to GitHub
   git init
   git add .
   git commit -m "Initial commit: AI03 Fact Extraction System"
   git remote add origin <your-github-repo-url>
   git push -u origin main
   ```

3. **On Render:**
   - Go to https://dashboard.render.com
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Render auto-detects the `render.yaml` configuration
   - Click "Create Web Service"
   - Wait 2-3 minutes for deployment

4. **Access:**
   - Your app will be live at: `https://ai03-fact-extraction-xxxx.onrender.com`
   - Demo UI: `https://your-url.onrender.com/demo`
   - API Docs: `https://your-url.onrender.com/docs`

### Option 2: Deploy to Railway

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize project
railway init

# Deploy
railway up

# Get URL
railway domain
```

### Option 3: Deploy to Fly.io

```bash
# Install Fly CLI (Windows)
# Download from: https://fly.io/docs/hands-on/install-flyctl/

# Login
fly auth login

# Launch (creates fly.toml automatically)
fly launch --name ai03-fact-extraction

# Deploy
fly deploy
```

## Environment Configuration

No environment variables required! The system is fully self-contained.

## Deployment Verification

After deployment, verify with:

```bash
# Health check
curl https://your-url.com/

# Test extraction
curl -X POST https://your-url.com/api/extract \
  -H "Content-Type: application/json" \
  -d '{"content": "Apple Inc. was founded in 1976."}'

# Verify determinism
curl -X POST https://your-url.com/api/verify-determinism \
  -H "Content-Type: application/json" \
  -d '{"content": "Test content"}'
```

## Free Tier Limits

### Render Free Tier:
- ✅ 750 hours/month
- ✅ Sleeps after 15 min inactivity
- ✅ Persistent disk (SQLite works)
- ✅ Sufficient for demo purposes

### Railway Free Tier:
- ✅ $5/month credit
- ✅ Always on
- ✅ Fast deployments

### Fly.io Free Tier:
- ✅ 3 shared VMs
- ✅ 3GB persistent storage
- ✅ Global deployment

## Deployment Checklist

- [x] Code pushed to Git
- [x] requirements.txt present
- [x] Procfile configured
- [x] Tests passing locally
- [x] Server runs locally
- [ ] Deployed to hosting platform
- [ ] Live URL accessible
- [ ] Demo UI working
- [ ] API endpoints responding
- [ ] Determinism verified online

## Troubleshooting

**Issue: Server won't start**
- Check logs: `railway logs` or Render dashboard
- Verify Python version: 3.11+ required
- Check dependencies installed correctly

**Issue: Database errors**
- SQLite automatically creates database
- Check file permissions on hosting platform
- Render persistent disk enabled by default

**Issue: Slow first request**
- Free tiers sleep after inactivity
- First request wakes up server (30-60s)
- Normal behavior on free tier

## Next Steps After Deployment

1. Get your live demo URL
2. Test all API endpoints
3. Run determinism verification
4. Share URL in submission

Your submission must include:
- ✅ Source code repository URL
- ✅ Live demo URL
- ✅ README with local/deploy instructions
- ✅ Passing test suite
