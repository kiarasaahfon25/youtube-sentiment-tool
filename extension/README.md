# SentimentLens Chrome Extension

Side panel UI for the YouTube Sentiment backend. Uses the Chrome **Side Panel API** (Chrome 114+).

## Load in Chrome

1. Start the backend:
   ```bash
   cd backend
   uvicorn app:app --reload --host 127.0.0.1 --port 8000
   ```

2. Open `chrome://extensions`
3. Enable **Developer mode**
4. Click **Load unpacked**
5. Select this `extension/` folder

## Usage

1. Navigate to any YouTube video (`watch`, `shorts`, or `youtu.be`)
2. Click the **SentimentLens** extension icon — opens the **side panel**
3. Analysis runs automatically via `POST /analyze`
4. Switching videos or tabs re-triggers analysis when the panel is visible

## Side panel behavior

- Enabled only on YouTube tabs (disabled elsewhere)
- Fills the full side panel height with scrollable content
- Responsive width from 280px up to the panel size

## Configuration

Edit `sidepanel.js`:

```javascript
const API_BASE = "http://127.0.0.1:8000";
const MAX_COMMENTS = 50;  // set to null to fetch all comments
```

## Files

| File | Role |
|------|------|
| `manifest.json` | Side panel + service worker config |
| `background.js` | Enables panel on YouTube, handles navigation events |
| `sidepanel.html` | Side panel UI (shared page) |
| `sidepanel.css` | Responsive side panel styles |
| `sidepanel.js` | Backend API integration |
