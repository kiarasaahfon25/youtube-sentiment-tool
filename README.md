# YouTube Comment Sentiment Analysis Extension

An AI-powered Chrome extension that analyzes YouTube video comment sections to uncover audience sentiment, and key topics.

<img width="1000" height="500" alt="ytsentimentanalysis" src="https://github.com/user-attachments/assets/d252fedd-d317-4637-81c7-b106d57c39c2" />

## Features

* **Sentiment Analysis**

  * Applies the RoBERTa-based Twitter sentiment analysis model to classify YouTube comments as positive, neutral, or negative.

* **Comment Relevance Analysis**

  * Uses Sentence Transformers to generate contextual embeddings and measure comment relevance to the video context through cosine similarity.

* **Topic Discovery**
  * Generates comment embeddings using Sentence Transformers and applies BERTopic with HDBSCAN clustering to group related discussions.

* **AI-Generated Insights**
   * Uses representative comments from top BERTopic-generated clusters to produce meaningful topic labels and audience insights.


* **Chrome Extension Interface**

  * Provides analysis directly while watching YouTube videos.
  * Displays sentiment trends, and top topics

## Tech Stack

### Backend / NLP Pipeline

* Python
* Hugging Face Transformers
* Sentence Transformers
* BERTopic
* Google Gemini API
* Natural Language Processing (NLP)
* Machine Learning

### Browser Extension

* JavaScript
* Chrome Extension Manifest V3
* Chrome Side Panel API
* HTML/CSS

### Machine Learning Techniques

* Transformer embeddings
* Sentiment classification
* Semantic similarity analysis
* Topic modeling
* Text clustering

## How It Works

1. User opens a YouTube video.
2. The extension retrieves video comments using the YouTube Data API.
3. Comments are processed through the NLP pipeline:

   * Cleaning and preprocessing
   * Sentiment classification
   * Topic extraction
   * AI summarization
4. Results are displayed in the extension interface.

## System Architecture

```
YouTube Video
      |
      v
YouTube Data API
      |
      v
Comment Processing Pipeline
      |
      +----------------+
      |                |
      v                v
Sentiment Model    Topic Modeling
      |                |
      +----------------+
               |
               v
        Gemini AI Summary
               |
               v
      Chrome Extension UI
```

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/kiarasaahfon25/youtube-sentiment-tool.git
cd youtube-sentiment-tool
```

### 2. Install Backend Dependencies

Requires Python 3.11. A virtual environment keeps these packages separate from anything else on your machine.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

To change a dependency, edit `backend/requirements.in`, then run:

```bash
pip install -r backend/requirements.in
pip freeze > backend/requirements.txt
```

### 3. Configure API Keys

Create a `.env` file in the project root:

```
YT_API_KEY=your_api_key
GEMINI_API_KEY=your_api_key
```

### 4. Run the Backend

With the virtual environment active:

```bash
cd backend
uvicorn app:app --host 127.0.0.1 --port 8000
```

The first start downloads the models, so it takes longer. Check it is running at http://127.0.0.1:8000/health.

Results are saved in `backend/cache.db` for 24 hours, so reopening a video is instant and uses no API quota. The Refresh button analyzes it again. To clear the cache, stop the backend and delete that file. Change `CACHE_TTL_HOURS` in `backend/cache.py` to keep results for longer or shorter.

### 5. Load the Chrome Extension

1. Open Chrome.
2. Navigate to:

```
chrome://extensions/
```

3. Enable Developer Mode.
4. Select **Load unpacked**.
5. Choose the extension folder.


## Future Improvements

* Continue to investigate sentiment classifications and assess which ones are wrong and how accurate the model is
* Add multilingual sentiment support.
* Deploy backend using Docker and cloud infrastructure.
* Improve real-time comment analysis performance.

## License

This project is for educational and porfolio purposes.
