# Quick Start: Ollama-Powered Chatbot

## In 3 Steps

### Step 1: Download & Install Ollama (5 minutes)
```
1. Visit: https://ollama.ai
2. Click "Download for Windows"
3. Run installer
4. Restart computer
```

### Step 2: Pull a Model (10-15 minutes, first time only)
```powershell
# Open PowerShell and run:
ollama pull neural-chat
```

### Step 3: Start Everything
```powershell
# Terminal 1 - Start Ollama (auto-starts in background after install)
# Terminal 2 - Start backend
python backend/app.py

# Then open in browser:
http://127.0.0.1:5000
```

## That's It! 🎉

Now your chatbot will use Ollama for intelligent responses. You'll see a 🤖 emoji on responses from the AI model.

## Verify It's Working

1. Click the chat bubble 💬 (bottom right)
2. Type: "How do I reduce water stress in cotton?"
3. You should see a response with 🤖 emoji

## If You See "(fallback)" Instead

Your chatbot is using the rule-based fallback. This means:
- Ollama is not running
- Or a model hasn't been installed

**Solution:**
```powershell
# Check Ollama is installed:
ollama list

# If not, install:
ollama pull neural-chat

# Verify Ollama is running:
# - Check system tray (bottom right) for Ollama icon
# - Or manually start: ollama serve
```

## Model Recommendations

| Situation | Command |
|-----------|---------|
| **Best balance** | `ollama pull neural-chat` |
| **Want more power** | `ollama pull mistral` |
| **Computer is slow** | `ollama pull orca-mini` |
| **Want Meta's model** | `ollama pull llama2` |

## Chatbot Capabilities

Once Ollama is running:
- ✅ Ask natural language questions
- ✅ Get advice on water stress management
- ✅ Submit predictions: "crop:Cotton, electricity:120, gap:20"
- ✅ Get farming-specific tips
- ✅ Ask about map navigation

## Troubleshooting

**Chatbot very slow?**
- Your model is too large
- Try: `ollama pull orca-mini` (2GB, fast)

**Chatbot not responding?**
- Start Ollama: System tray → Ollama → or `ollama serve`
- Check model installed: `ollama list`

**Want to switch models?**
- Edit `backend/app.py` line ~149
- Change `'model': 'neural-chat'` to your preferred model
- Restart backend

## Full Documentation

- See [CHATBOT_UPGRADE.md](CHATBOT_UPGRADE.md) for detailed setup
- See [OLLAMA_SETUP.md](OLLAMA_SETUP.md) for troubleshooting

Enjoy! 🤖💧
