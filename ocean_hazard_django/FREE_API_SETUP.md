# Free Image Classification API Setup Guide

## 🆓 Best FREE Options for Image Classification

### Option 1: Hugging Face Inference API (RECOMMENDED)
**Cost**: 100% FREE forever  
**Limits**: 1,000 requests/day (generous)  
**Setup Time**: 2 minutes

#### Steps:
1. **Get Free API Token**:
   - Go to: https://huggingface.co/settings/tokens
   - Click "New token"
   - Name: "ocean-hazard-classifier"
   - Type: Read
   - Copy the token (starts with `hf_...`)

2. **Add to .env file**:
```bash
HUGGINGFACE_TOKEN=hf_your_token_here
```

3. **Test it**:
```bash
python quick_test_classification.py
```

**✅ Already configured in your project!**

---

### Option 2: Together AI (Vision Models)
**Cost**: FREE $25 credit (no card required)  
**Limits**: Lasts for ~5,000 images  
**Models**: Llama 3.2 Vision (excellent for hazard detection)

#### Steps:
1. **Sign up**: https://api.together.xyz/signup
2. **Get API key**: https://api.together.xyz/settings/api-keys
3. **Add to .env**:
```bash
TOGETHER_API_KEY=your_key_here
```

---

### Option 3: Replicate (Free Tier)
**Cost**: FREE $1 credit monthly  
**Limits**: ~100 images/month  
**Models**: BLIP, CLIP, LLaVA

#### Steps:
1. **Sign up**: https://replicate.com/signin
2. **Get API token**: https://replicate.com/account/api-tokens
3. **Add to .env**:
```bash
REPLICATE_API_TOKEN=your_token_here
```

---

### Option 4: Groq (Fast & Free)
**Cost**: FREE  
**Limits**: 14,400 requests/day  
**Speed**: 10x faster than others

#### Steps:
1. **Sign up**: https://console.groq.com/
2. **Get API key**: https://console.groq.com/keys
3. **Add to .env**:
```bash
GROQ_API_KEY=gsk_your_key_here
```

---

## 🚀 QUICK START (Hugging Face)

Since you already have the code, just get a Hugging Face token:

### 1. Get Token (30 seconds):
```
https://huggingface.co/settings/tokens
→ Click "New token"
→ Name: ocean-classifier
→ Type: Read
→ Copy token
```

### 2. Add to .env:
```bash
# In D:\projects\sagarsetu\ocean_hazard_django\.env
HUGGINGFACE_TOKEN=hf_AbCdEfGhIjKlMnOpQrStUvWxYz1234567890
```

### 3. Test:
```bash
cd D:\projects\sagarsetu\ocean_hazard_django
venv\Scripts\python.exe quick_test_classification.py
```

---

## 📊 Comparison

| Service | Free Tier | Speed | Accuracy | Best For |
|---------|-----------|-------|----------|----------|
| **Hugging Face** | 1,000/day | Medium | Good | Testing/Development |
| **Together AI** | $25 credit | Fast | Excellent | Production (small) |
| **Replicate** | $1/month | Slow | Good | Hobby projects |
| **Groq** | 14,400/day | Very Fast | Good | High volume testing |

---

## 💡 RECOMMENDATION

**Use Hugging Face** - It's already configured in your code!

Just:
1. Get free token from https://huggingface.co/settings/tokens
2. Add to `.env` file
3. Done! No credit card, no payment, free forever

---

## 🔧 If Hugging Face Models Are Down

I'll create a multi-provider fallback system that tries:
1. Hugging Face first
2. Then Together AI
3. Then Replicate
4. Then Groq

This way, you always have a working classifier!

---

## ⚡ INSTANT SETUP

Run this command to get started:

```bash
# Open Hugging Face to get token
start https://huggingface.co/settings/tokens

# After getting token, add to .env
echo HUGGINGFACE_TOKEN=your_token_here >> .env
```

That's it! 🎉
