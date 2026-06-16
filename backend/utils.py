import re


def clean_text(text):
    text = text.lower()

    # remove links
    text = re.sub(r"http\S+", "", text)

    # remove special characters
    text = re.sub(r"[^a-zA-Z0-9\s]", "", text)

    # remove extra spaces
    text = re.sub(r"\s+", " ", text).strip()
     
    #removes numbers in between words
    text = re.sub(r"(?<=\D)\d+(?=\D)", "", text)

    return text 