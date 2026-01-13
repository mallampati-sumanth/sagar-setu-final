"""
Quick setup script to get your FREE API key for image classification
"""

print("""
╔══════════════════════════════════════════════════════════════╗
║  🆓 FREE IMAGE CLASSIFICATION - GET YOUR API KEY            ║
╚══════════════════════════════════════════════════════════════╝

📋 EASIEST OPTION: Hugging Face (Recommended)

Step 1: Get Your FREE Token
   → Open: https://huggingface.co/settings/tokens
   → Click "New token"
   → Name: ocean-classifier
   → Type: Read
   → Copy the token (starts with hf_...)

Step 2: Add to .env file
   → Open: D:\\projects\\sagarsetu\\ocean_hazard_django\\.env
   → Add this line:
   
   HUGGINGFACE_TOKEN=hf_your_token_here
   
   (Replace with your actual token)

Step 3: Test it!
   → Run: python quick_test_classification.py

═══════════════════════════════════════════════════════════════

🎯 ALTERNATIVE OPTIONS (if Hugging Face doesn't work):

Option 2: Together AI (Excellent for production)
   ✓ FREE $25 credit (no card needed)
   ✓ ~5,000 images free
   ✓ Sign up: https://api.together.xyz/signup
   ✓ Get key: https://api.together.xyz/settings/api-keys
   ✓ Add to .env: TOGETHER_API_KEY=your_key_here

Option 3: Groq (Super fast)
   ✓ FREE 14,400 requests/day
   ✓ Very fast processing
   ✓ Sign up: https://console.groq.com/
   ✓ Get key: https://console.groq.com/keys
   ✓ Add to .env: GROQ_API_KEY=gsk_your_key_here

═══════════════════════════════════════════════════════════════

💡 SMART FALLBACK SYSTEM

Your classifier now tries ALL available APIs automatically:
   1. Hugging Face (if token available)
   2. Together AI (if key available)
   3. Groq (if key available)
   4. Falls back to text-based detection

You can add multiple API keys and it will use whichever works!

═══════════════════════════════════════════════════════════════

❓ NEED HELP?

   • Can't get token? Check: https://huggingface.co/docs/hub/security-tokens
   • API not working? The system will automatically try other providers
   • Still stuck? All APIs down? It will use text-based classification

═══════════════════════════════════════════════════════════════

✅ WHAT TO DO NOW:

   1. Press Enter to open Hugging Face token page
   2. Create your token
   3. Copy it
   4. Add to .env file
   5. Run: python quick_test_classification.py

Press Enter to open Hugging Face...
""")

import webbrowser
input()
webbrowser.open("https://huggingface.co/settings/tokens")

print("""
✅ Browser opened!

After getting your token:
   1. Copy the token (hf_...)
   2. Open: D:\\projects\\sagarsetu\\ocean_hazard_django\\.env
   3. Add: HUGGINGFACE_TOKEN=your_token_here
   4. Save the file
   5. Run: python quick_test_classification.py

Done! 🎉
""")
