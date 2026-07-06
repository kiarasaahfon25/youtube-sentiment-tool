import os

from dotenv import load_dotenv
from google import genai
#import google.generativeai as genai
from keybert import KeyBERT


load_dotenv()

GEMINI_MODEL = "gemini-2.5-flash"
kw_model = KeyBERT()


def _get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in environment.")

    return genai.Client(api_key=api_key)


def generate_cluster_label(sample_comments, video_title=""):
    """Generate a short 2-5 word topic label for a comment cluster."""
    if not sample_comments:
        return "Miscellaneous"
    #due to token limitations, max of 8 comments are sent to llm 
    #can always increase numbver later on
    comments_text = "\n".join(f"- {c}" for c in sample_comments[:8])
    context = f'Video title: "{video_title}"\n' if video_title else ""

    prompt = (
        f"{context}"
        "These YouTube comments belong to the same topic cluster. "
        "Reply with ONLY a short topic label (2-5 words, no quotes, no explanation).\n\n"
        f"Comments:\n{comments_text}"
    )

    try:
        client = _get_client()
        
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt
        )

        # remove whitespace, double quotes and single quotes from label
        label = response.text.strip().strip('"').strip("'")

        return label if label else _fallback_label(sample_comments)

    except Exception as e:
        print("Gemini error:", e)
        return _fallback_label(sample_comments)

#use keybert to extract keywords as a fallback method
def _fallback_label(sample_comments):
    text = " ".join(sample_comments[:40])  # use first 40 comments or fewer
    #keyword extraction
    keywords = kw_model.extract_keywords(
        text,
        keyphrase_ngram_range=(1, 4), # consider 1 to 4 words
        stop_words='english', #remove stop wards
        top_n=5 #return top 5 keywords/phrases
    )
    # keywords is a list of tuples: [(keyword, score), ...]
    return keywords[0][0] if keywords else "General discussion" #return keyword ranked as number 1
